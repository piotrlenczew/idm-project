"""Agent z tool callingiem. Pętla agenta jest napisana jawnie, bez frameworka.

Schemat (agent startuje od zwykłego retrievalu i dobiera tylko to, czego brakuje):
    1. Retrieval pytaniem, jak w zwykłym RAG (top `TOP_K`) – fragmenty [1]…[TOP_K].
    2. Model dostaje pytanie, te fragmenty i dwa narzędzia:
       - `search_docs(query)` – osobne wyszukiwanie części pytania, której fragmenty nie pokrywają,
       - `read_next(n)` – następny chunk po fragmencie [n] w tym samym pliku (dalszy ciąg tekstu
         albo następny slajd).
       Jeśli zwrócił `tool_calls` → wykonaj narzędzia, dopisz wyniki jako wiadomości `role="tool"`
       i zapytaj ponownie (najwyżej `AGENT_MAX_ROUNDS` razy). Jeśli odpowiedział tekstem → koniec.
    3. Odpowiedź końcowa: osobne wywołanie, takie samo jak w zwykłym RAG (`generate.build_messages`
       z niezmienionym promptem + structured output `Answer`), z wszystkimi zebranymi fragmentami.

Gdy model od razu kończy, odpowiedź końcowa dostaje dokładnie ten sam kontekst i prompt co RAG,
więc różnice względem RAG wynikają tylko z wywołań narzędzi.

Fragmenty mają numery globalne w obrębie pytania ([1], [2], … przez wszystkie wywołania; ten sam
chunk zwrócony drugi raz zachowuje numer), a kontekst odpowiedzi końcowej ma te same numery.
Dzięki temu `AgentResult` ma ten sam interfejs co `RagResult` (cytowania → źródła mapuje kod),
a ewaluacja i sędzia traktują agenta tak samo jak zwykły RAG.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from openai import OpenAI

from rag.config import Settings
from rag.generate import Answer, RagResult, build_messages
from rag.llm import chat_kwargs, llm_client
from rag.retrieve import Hit, next_chunk, retrieve
from rag.structured import complete_structured

# Prompt i opisy narzędzi po angielsku, bo materiały i zestaw testowy są po angielsku.
SYSTEM_PROMPT = """You check whether the fragments found for a question are enough to answer it.
You do not write the answer: it will be written later from the fragments.
Read the question and the numbered fragments, then:
- If a part of the question is not covered by any fragment (e.g. the second part of "what is X
  and how do you do Y"), call search_docs with a short query for that part: its key terms
  (commands, function names, concepts), not the whole question.
- If a fragment is about the question but stops before the needed information (e.g. it ends in
  the middle of a list, an example or an explanation), call read_next with its number.
- If the fragments cover every part of the question, or the question is not about the course
  materials, reply with the single word DONE and nothing else."""

SEARCH_DOCS_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "search_docs",
        "description": "Searches the course materials and returns the best matching fragments.",
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "Short search query."}},
            "required": ["query"],
        },
    },
}

READ_NEXT_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "read_next",
        "description": (
            "Returns the fragment that follows fragment [n] in the same document "
            "(the continuation of the text or the next slide)."
        ),
        "parameters": {
            "type": "object",
            "properties": {"n": {"type": "integer", "description": "Fragment number, e.g. 2."}},
            "required": ["n"],
        },
    },
}

TOOLS = [SEARCH_DOCS_TOOL, READ_NEXT_TOOL]
TOOL_ARGUMENTS = {"search_docs": {"query"}, "read_next": {"n"}}
TOOL_EXAMPLES = 'search_docs({"query": "git rebase"}) or read_next({"n": 2})'

# Limity pętli (rundy, fragmenty, k, tokeny) są w `Settings` (`AGENT_*` w `.env`).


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
    """Wynik agenta: to samo co `RagResult` (`hits` = wszystkie zebrane fragmenty) + ślad kroków."""

    steps: list[AgentStep] = field(default_factory=list)

    @property
    def tool_calls(self) -> list[AgentStep]:
        """Wywołania narzędzi przez model, w kolejności (bez startowego retrievalu)."""
        return [s for s in self.steps if s.kind == "tool_call" and not s.arguments.get("auto")]


class ToolError(ValueError):
    """Błędne wywołanie narzędzia – opis wraca do modelu jako wynik narzędzia, pętla trwa dalej."""


class SeenFragments:
    """Fragmenty zebrane przez agenta, z numerami globalnymi w obrębie jednego pytania."""

    def __init__(self, max_fragments: int) -> None:
        self.max_fragments = max_fragments
        self.hits: list[Hit] = []
        self._numbers: dict[str, int] = {}

    def add(self, hits: list[Hit]) -> tuple[list[int], bool]:
        """Dodaje chunki (powtórzony chunk zachowuje numer) i zwraca ich numery.

        Po osiągnięciu `max_fragments` nowe chunki są pomijane; drugi element wyniku mówi,
        czy coś pominięto.
        """
        numbers, skipped = [], False
        for hit in hits:
            key = hit.id or f"{hit.source_ids}|{hit.metadata.get('start')}"
            if key not in self._numbers:
                if len(self.hits) >= self.max_fragments:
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
        shown = shown or set()
        parts = []
        for n in numbers:
            hit = self.hits[n - 1]
            body = "(already shown above)" if n in shown else hit.text
            parts.append(f"[{n}] ({hit.label()})\n{body}")
        return "\n\n".join(parts)


def search_docs(
    settings: Settings, seen: SeenFragments, query: Any, collection: str | None = None
) -> tuple[str, list[int]]:
    """Narzędzie `search_docs`: retrieval top `AGENT_SEARCH_K`; zwraca tekst i numery."""
    if not isinstance(query, str) or not query.strip():
        raise ToolError('search_docs needs a non-empty "query" string.')
    shown = set(range(1, len(seen.hits) + 1))
    hits = retrieve(query, settings, k=settings.agent_search_k, collection=collection)
    numbers, skipped = seen.add(hits)
    text = seen.format(numbers, shown) if numbers else "No results."
    if skipped:
        text += f"\n\nFragment limit reached ({seen.max_fragments}). Reply DONE."
    return text, numbers


def read_next(
    settings: Settings, seen: SeenFragments, n: Any, collection: str | None = None
) -> tuple[str, list[int]]:
    """Narzędzie `read_next`: chunk po fragmencie [n] w tym samym pliku."""
    # Małe modele piszą numer jako tekst („2”, „[2]”) albo liczbę zmiennoprzecinkową (2.0).
    if isinstance(n, str) and n.strip().strip("[]").isdigit():
        n = int(n.strip().strip("[]"))
    if isinstance(n, float) and n.is_integer():
        n = int(n)
    if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= len(seen.hits):
        raise ToolError(f'"n" must be the number of a fragment you have seen (1-{len(seen.hits)}).')
    hit = next_chunk(seen.hits[n - 1], settings, collection)
    if hit is None:
        return f"Fragment [{n}] is the end of its document.", []
    shown = set(range(1, len(seen.hits) + 1))
    numbers, skipped = seen.add([hit])
    if skipped:
        return f"Fragment limit reached ({seen.max_fragments}). Reply DONE.", []
    return seen.format(numbers, shown), numbers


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
    settings: Settings,
    seen: SeenFragments,
    name: str,
    raw_args: str | None,
    collection: str | None = None,
) -> AgentStep:
    """Wykonuje jedno wywołanie narzędzia; błąd zamienia na krok z opisem zamiast wyjątku."""
    args: dict[str, Any] = {}
    try:
        args = parse_arguments(raw_args)
        if name not in TOOL_ARGUMENTS:
            raise ToolError(f"Unknown tool: {name}. Available tools: search_docs, read_next.")
        unknown = set(args) - TOOL_ARGUMENTS[name]
        if unknown:
            raise ToolError(f"Unknown arguments: {', '.join(sorted(unknown))}.")
        missing = TOOL_ARGUMENTS[name] - set(args)
        if missing:
            raise ToolError(f"Missing argument: {', '.join(sorted(missing))}.")
        tool = search_docs if name == "search_docs" else read_next
        result, numbers = tool(settings, seen, **args, collection=collection)
        return AgentStep("tool_call", result, {"name": name, **args}, numbers)
    except ToolError as err:
        details = {"name": name, **args} if args else {"name": name, "raw": raw_args}
        message = f"Error: {err} Example: {TOOL_EXAMPLES}."
        return AgentStep("tool_call", message, details, error=str(err))


def run_agent(
    question: str,
    settings: Settings,
    max_rounds: int | None = None,
    on_step: Callable[[AgentStep], None] | None = None,
    client: OpenAI | None = None,
    collection: str | None = None,
) -> AgentResult:
    """Uruchamia agenta (retrieval, pętla narzędzi, odpowiedź końcowa); kroki przekazuje do `on_step`."""
    client = client or llm_client(settings)
    max_rounds = max_rounds or settings.agent_max_rounds
    seen = SeenFragments(settings.agent_max_fragments)
    steps: list[AgentStep] = []

    def record(step: AgentStep) -> None:
        steps.append(step)
        if on_step:
            on_step(step)

    # 1. Startowy retrieval – ten sam co w zwykłym RAG (`generate.answer_question`).
    t0 = time.perf_counter()
    numbers, _ = seen.add(retrieve(question, settings, k=settings.top_k, collection=collection))
    tool_s = time.perf_counter() - t0
    context = seen.format(numbers) if numbers else "No fragments found."
    start = {"name": "search_docs", "query": question, "auto": True}
    record(AgentStep("tool_call", context, start, numbers))
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Question: {question}\n\nFragments:\n{context}"},
    ]

    # 2. Pętla narzędzi.
    llm_s = 0.0
    for _ in range(max_rounds):
        t0 = time.perf_counter()
        response = client.chat.completions.create(
            **chat_kwargs(settings),
            messages=messages,
            tools=TOOLS,
            max_tokens=settings.agent_loop_max_tokens,
        )
        llm_s += time.perf_counter() - t0
        message = response.choices[0].message

        if not message.tool_calls:  # brak wywołań narzędzi → koniec zbierania fragmentów
            record(AgentStep("done", message.content or ""))
            break

        # Odpowiedź asystenta z tool_calls musi trafić do historii PRZED wynikami narzędzi.
        messages.append(message.model_dump(exclude_none=True))
        for call in message.tool_calls:
            t0 = time.perf_counter()
            step = call_tool(
                settings, seen, call.function.name, call.function.arguments, collection
            )
            tool_s += time.perf_counter() - t0
            record(step)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": step.content})
    else:
        record(AgentStep("done", f"limit rund ({max_rounds})"))

    # 3. Odpowiedź końcowa – jak w zwykłym RAG, numeracja fragmentów jak w wynikach narzędzi.
    t0 = time.perf_counter()
    answer, mode = complete_structured(
        client, settings, build_messages(question, seen.hits), Answer
    )
    llm_s += time.perf_counter() - t0
    return AgentResult(
        question, answer, seen.hits, mode, round(tool_s, 2), round(llm_s, 2), steps=steps
    )
