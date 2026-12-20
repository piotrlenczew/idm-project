"""Agent z tool callingiem. Pętla agenta jest napisana jawnie, bez frameworka.

Schemat:
    1. Wyślij historię rozmowy + definicje narzędzi do LLM.
    2. Jeśli model zwrócił `tool_calls` → wykonaj każde narzędzie, dopisz wynik jako
       wiadomość `role="tool"` i wróć do kroku 1.
    3. Jeśli model odpowiedział tekstem (albo skończył się limit kroków) → koniec wyszukiwania.
    4. Odpowiedź końcowa: wszystkie fragmenty, które agent zobaczył, idą jako kontekst do tej samej
       generacji co w zwykłym RAG (`generate.build_messages` + structured output `Answer`), z promptem
       RAG uzupełnionym o reguły czytania kontekstu (`ANSWER_PROMPT`).

Prompty wynikają z analizy błędów E2 (`eval/after_second_stage/error_analysis.md`): pytania złożone
tracą drugą część, gdy jedno zapytanie obejmuje obie (grupa B), a model źle czyta dobry kontekst –
pomija odpowiedź w tytule slajdu albo nie odpowiada wprost (grupa E).

Fragmenty z narzędzi mają numery globalne w obrębie pytania ([1], [2], … przez wszystkie wywołania;
ten sam chunk zwrócony drugi raz zachowuje numer), a kontekst odpowiedzi końcowej ma te same
numery. Dzięki temu `AgentResult` ma ten sam interfejs co `RagResult` (cytowania → źródła mapuje
kod), a ewaluacja i sędzia traktują agenta tak samo jak zwykły RAG.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from openai import OpenAI

from rag.config import Settings
from rag.generate import SYSTEM_PROMPT as RAG_PROMPT
from rag.generate import Answer, RagResult, build_messages
from rag.llm import chat_kwargs, llm_client
from rag.retrieve import Hit, retrieve
from rag.structured import complete_structured

# Prompt i opis narzędzia po angielsku, bo materiały i zestaw testowy są po angielsku.
SYSTEM_PROMPT = """You search a knowledge base of course materials for the fragments needed to answer
a question. You do not write the answer: it will be written later from the fragments you found.
How to search:
- If the question has several parts (e.g. "what is X and how do you do Y"), call search_docs
  separately for each part.
- Write short queries with the key terms of one part (commands, function names, concepts),
  not the whole question.
- Read the numbered fragments you get. If a part is still not covered, search again with other
  words (a synonym, the name of the command or concept).
- When every part is covered, or you have searched each part and the materials do not cover it,
  reply with the single word DONE and nothing else."""

# Reguły dodane do promptu RAG tylko dla odpowiedzi końcowej agenta.
ANSWER_PROMPT = (
    RAG_PROMPT
    + """- If the question has several parts, answer every part, each with its own [n] markers.
- Start with the direct answer to what is asked (yes/no, the name of the concept, the value),
  then explain it briefly.
- Slide titles and headings are content too: the answer may be in a title (e.g. "QUADRATIC
  COMPLEXITY") and not in the bullet points below it.
"""
)

SEARCH_DOCS_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "search_docs",
        "description": "Searches the course materials and returns the best matching fragments.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query."},
                "k": {"type": "integer", "description": "Number of fragments, 1-6.", "default": 4},
            },
            "required": ["query"],
        },
    },
}


@dataclass
class AgentStep:
    """Jeden krok śladu agenta (do wyświetlenia w terminalu i zapisu w wynikach ewaluacji)."""

    kind: str  # "tool_call" | "done"
    content: str
    arguments: dict[str, Any] = field(default_factory=dict)
    numbers: list[int] = field(default_factory=list)  # numery fragmentów z wyniku narzędzia
    error: str = ""  # błędne wywołanie narzędzia (opis wrócił do modelu)


@dataclass
class AgentResult(RagResult):
    """Wynik agenta: to samo co `RagResult` (`hits` = wszystkie zobaczone fragmenty) + ślad kroków."""

    steps: list[AgentStep] = field(default_factory=list)

    @property
    def tool_calls(self) -> list[AgentStep]:
        """Wywołania narzędzi w kolejności."""
        return [s for s in self.steps if s.kind == "tool_call"]


# Limity chroniące okno kontekstu (8192 tokenów) i czas odpowiedzi:
MAX_FRAGMENTS = 12  # różnych fragmentów na pytanie (kontekst odpowiedzi końcowej ≤ ~8 tys. znaków)
MAX_K = 6  # fragmentów na jedno wywołanie search_docs
# Wywołanie narzędzia to kilkadziesiąt tokenów; limit ucina szkice odpowiedzi, które model pisze
# zamiast „DONE” (odpowiedź końcowa i tak powstaje osobno, bez tego limitu).
LOOP_MAX_TOKENS = 256


class ToolError(ValueError):
    """Błędne wywołanie narzędzia – opis wraca do modelu jako wynik narzędzia, pętla trwa dalej."""


class SeenFragments:
    """Fragmenty zobaczone przez agenta, z numerami globalnymi w obrębie jednego pytania."""

    def __init__(self) -> None:
        self.hits: list[Hit] = []
        self._numbers: dict[str, int] = {}

    def add(self, hits: list[Hit]) -> tuple[list[int], bool]:
        """Dodaje chunki (powtórzony chunk zachowuje numer) i zwraca ich numery.

        Po osiągnięciu `MAX_FRAGMENTS` nowe chunki są pomijane; drugi element wyniku mówi,
        czy coś pominięto.
        """
        numbers, skipped = [], False
        for hit in hits:
            key = hit.id or f"{hit.source_ids}|{hit.metadata.get('start')}"
            if key not in self._numbers:
                if len(self.hits) >= MAX_FRAGMENTS:
                    skipped = True
                    continue
                self.hits.append(hit)
                self._numbers[key] = len(self.hits)
            numbers.append(self._numbers[key])
        return numbers, skipped

    def format(self, numbers: list[int], shown: set[int] | None = None) -> str:
        """Tekst dla modelu – ten sam format co kontekst w `generate.format_context`.

        Fragmenty z `shown` (już pokazane modelowi) dostają tylko numer i etykietę.
        """
        if not numbers:
            return "No results."
        shown = shown or set()
        parts = []
        for n in numbers:
            hit = self.hits[n - 1]
            body = "(already shown above)" if n in shown else hit.text
            parts.append(f"[{n}] ({hit.label()})\n{body}")
        return "\n\n".join(parts)


def search_docs(
    settings: Settings, seen: SeenFragments, query: Any = None, k: Any = None
) -> tuple[str, list[int]]:
    """Narzędzie `search_docs`: retrieval; zwraca tekst dla modelu i numery fragmentów."""
    if not isinstance(query, str) or not query.strip():
        raise ToolError('search_docs needs a non-empty "query" string.')
    try:
        k = settings.top_k if k is None else max(1, min(int(k), MAX_K))
    except (TypeError, ValueError):
        raise ToolError(f'"k" must be an integer from 1 to {MAX_K}.') from None
    shown = set(range(1, len(seen.hits) + 1))
    numbers, skipped = seen.add(retrieve(query, settings, k=k))
    text = seen.format(numbers, shown)
    if skipped:
        text += f"\n\nFragment limit reached ({MAX_FRAGMENTS}). Reply DONE."
    return text, numbers


def parse_arguments(raw: str | None) -> dict[str, Any]:
    """Argumenty wywołania narzędzia z JSON-a; błędny JSON → `ToolError` z opisem dla modelu."""
    try:
        args = json.loads(raw or "{}")
    except json.JSONDecodeError as err:
        raise ToolError(f"Arguments are not valid JSON ({err.msg}).") from None
    if not isinstance(args, dict):
        raise ToolError("Arguments must be a JSON object.")
    return args


def call_tool(
    settings: Settings, seen: SeenFragments, name: str, raw_args: str | None
) -> AgentStep:
    """Wykonuje jedno wywołanie narzędzia; błąd zamienia na krok z opisem zamiast wyjątku."""
    args: dict[str, Any] = {}
    try:
        args = parse_arguments(raw_args)
        if name != "search_docs":
            raise ToolError(f"Unknown tool: {name}. Available tools: search_docs.")
        unknown = set(args) - {"query", "k"}
        if unknown:
            raise ToolError(f"Unknown arguments: {', '.join(sorted(unknown))}.")
        result, numbers = search_docs(settings, seen, **args)
        return AgentStep("tool_call", result, {"name": name, **args}, numbers)
    except ToolError as err:
        message = f'Error: {err} Example call: search_docs({{"query": "git rebase"}}).'
        details = {"name": name, **args} if args else {"name": name, "raw": raw_args}
        return AgentStep("tool_call", message, details, error=str(err))


def run_agent(
    question: str,
    settings: Settings,
    max_steps: int = 5,
    on_step: Callable[[AgentStep], None] | None = None,
    client: OpenAI | None = None,
) -> AgentResult:
    """Uruchamia pętlę agenta i odpowiedź końcową; każdy krok przekazuje do `on_step`."""
    client = client or llm_client(settings)
    seen = SeenFragments()
    steps: list[AgentStep] = []
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]
    tool_s = llm_s = 0.0

    def record(step: AgentStep) -> None:
        steps.append(step)
        if on_step:
            on_step(step)

    for _ in range(max_steps):
        t0 = time.perf_counter()
        response = client.chat.completions.create(
            **chat_kwargs(settings),
            messages=messages,
            tools=[SEARCH_DOCS_TOOL],
            max_tokens=LOOP_MAX_TOKENS,
        )
        llm_s += time.perf_counter() - t0
        message = response.choices[0].message

        if not message.tool_calls:  # brak wywołań narzędzi → koniec wyszukiwania
            record(AgentStep("done", message.content or ""))
            break

        # Odpowiedź asystenta z tool_calls musi trafić do historii PRZED wynikami narzędzi.
        messages.append(message.model_dump(exclude_none=True))
        for call in message.tool_calls:
            t0 = time.perf_counter()
            step = call_tool(settings, seen, call.function.name, call.function.arguments)
            tool_s += time.perf_counter() - t0
            record(step)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": step.content})
    else:
        record(AgentStep("done", f"limit kroków ({max_steps})"))

    if not seen.hits:
        # Agent nie znalazł nic (nie szukał, same błędne wywołania albo brak wyników) – szukamy
        # pytaniem, jak zwykły RAG (krok `auto`), żeby odpowiedź nie powstała bez kontekstu.
        t0 = time.perf_counter()
        result, numbers = search_docs(settings, seen, question)
        tool_s += time.perf_counter() - t0
        record(
            AgentStep(
                "tool_call",
                result,
                {"name": "search_docs", "query": question, "auto": True},
                numbers,
            )
        )

    # Odpowiedź końcowa: prompt RAG + reguły agenta, numeracja fragmentów jak w wynikach narzędzi.
    t0 = time.perf_counter()
    answer, mode = complete_structured(
        client, settings, build_messages(question, seen.hits, ANSWER_PROMPT), Answer
    )
    llm_s += time.perf_counter() - t0
    return AgentResult(
        question, answer, seen.hits, mode, round(tool_s, 2), round(llm_s, 2), steps=steps
    )
