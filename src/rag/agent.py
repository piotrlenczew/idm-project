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

Tryb `AGENT_MODE=autonomous` (plan narzędzi z docs/e1-baseline.md, „Zadanie agenta w E3”): bez startowego
retrievalu – model dostaje samo pytanie i sam szuka fragmentów narzędziami:
    - `search_docs(query, k?, sources?)` – retrieval jak w RAG, opcjonalnie tylko w wybranych plikach
      albo kursie (filtr po polu `source`; nazwy z `list_sources`),
    - `keyword_search(query, sources?)` – samo BM25 (dokładne słowa: komendy, flagi, nazwy),
    - `read_source(n)` – cała sekcja / strona PDF, z której pochodzi fragment [n],
    - `list_sources(course?)` – spis kursów i plików z tytułami wykładów.
Limit rund: `AGENT_AUTONOMOUS_MAX_ROUNDS`. Gdy agent nic nie znajdzie, odpowiedź końcowa dostaje
pusty kontekst (model odmawia) – bez awaryjnego retrievalu pytaniem, żeby wynik pokazywał, jak
model szuka sam.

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
from rag.retrieve import Hit, bm25_search, build_filter, next_chunk, retrieve
from rag.sources import SourceInfo, catalog, read_block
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
TOOL_EXAMPLES = 'search_docs({"query": "git rebase"}) or read_next({"n": 2})'

# --------------------------------------------------------------------------- tryb autonomous

AUTONOMOUS_PROMPT = """You find the fragments of course materials needed to answer a question.
You do not write the answer: it will be written later from the fragments you found.
Tools:
- search_docs(query, k?, sources?) – the best matching fragments (search by meaning). sources:
  optional list of file names or a course name from list_sources, to search only there.
- keyword_search(query, sources?) – fragments with the exact words (commands, flags, names).
- read_source(n) – the whole section or slide that fragment [n] comes from.
- list_sources(course?) – the courses and lecture files with their titles.
How to work:
- Start with search_docs. If the question names a lecture or a course, you may limit the search
  with sources.
- If the question has several parts, search for each part separately with a short query.
- Use keyword_search for exact commands, flags or function names.
- If fragment [n] is about the question but incomplete, call read_source with its number.
- If you are not sure the materials cover the topic, call list_sources and check the titles.
- When the fragments cover every part of the question, or the materials do not cover it, reply
  with the single word DONE and nothing else."""

_SOURCES_PARAM = {
    "type": "array",
    "items": {"type": "string"},
    "description": "Optional: file names or a course name from list_sources.",
}
AUTONOMOUS_TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "search_docs",
            "description": "Searches the course materials by meaning; returns the best fragments.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Short search query."},
                    "k": {"type": "integer", "description": "Number of fragments, 1-6."},
                    "sources": _SOURCES_PARAM,
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "keyword_search",
            "description": "Finds fragments containing the exact words (commands, flags, names).",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Exact words to find."},
                    "sources": _SOURCES_PARAM,
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_source",
            "description": "Returns the whole section or slide that fragment [n] comes from.",
            "parameters": {
                "type": "object",
                "properties": {"n": {"type": "integer", "description": "Fragment number."}},
                "required": ["n"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_sources",
            "description": "Lists the courses and lecture files with their titles.",
            "parameters": {
                "type": "object",
                "properties": {"course": {"type": "string", "description": "Optional course."}},
            },
        },
    },
]
AUTONOMOUS_EXAMPLES = 'search_docs({"query": "git rebase"}) or read_source({"n": 2})'
AUTONOMOUS_MAX_K = 6  # fragmentów na jedno search_docs w trybie autonomous
READ_SOURCE_MAX_CHARS = 2500  # dłuższa sekcja jest ucinana (okno kontekstu)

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


def fragment_number(n: Any, seen: SeenFragments) -> int:
    """Numer fragmentu z argumentu narzędzia; zły numer → `ToolError`."""
    # Małe modele piszą numer jako tekst („2”, „[2]”) albo liczbę zmiennoprzecinkową (2.0).
    if isinstance(n, str) and n.strip().strip("[]").isdigit():
        n = int(n.strip().strip("[]"))
    if isinstance(n, float) and n.is_integer():
        n = int(n)
    if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= len(seen.hits):
        if not seen.hits:
            raise ToolError('"n" must be the number of a fragment, but you have none yet.')
        raise ToolError(f'"n" must be the number of a fragment you have seen (1-{len(seen.hits)}).')
    return n


def read_next(
    settings: Settings, seen: SeenFragments, n: Any, collection: str | None = None
) -> tuple[str, list[int]]:
    """Narzędzie `read_next`: chunk po fragmencie [n] w tym samym pliku."""
    n = fragment_number(n, seen)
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


@dataclass
class ToolContext:
    """Stan narzędzi w obrębie jednego pytania (spis plików pobierany raz, przy pierwszej potrzebie)."""

    settings: Settings
    seen: SeenFragments
    collection: str | None = None
    _catalog: list[SourceInfo] | None = None
    # Wykonane wywołania (nazwa + argumenty) → numery wyników; powtórka nie robi retrievalu.
    done: dict[str, list[int]] = field(default_factory=dict)

    def catalog(self) -> list[SourceInfo]:
        """Pliki w kolekcji (z `sources.catalog`)."""
        if self._catalog is None:
            self._catalog = catalog(self.settings, self.collection)
        return self._catalog


def resolve_sources(values: Any, files: list[SourceInfo]) -> list[str] | None:
    """Argument `sources` → lista ścieżek plików (pole `source`); None = bez filtra.

    Przyjmuje ścieżkę (`mit-6-0001/MIT6_0001F16_Lec1.pdf`), nazwę pliku albo jej końcówkę
    (`MIT6_0001F16_Lec1.pdf`, `Lec1.pdf`) albo nazwę kursu (`mit-6-0001` = wszystkie jego pliki).
    """
    if values is None or values == [] or values == "":
        return None
    if isinstance(values, str):
        values = [values]
    if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
        raise ToolError('"sources" must be a list of file names or a course name.')
    resolved: list[str] = []
    for value in values:
        value = value.strip()
        matches = [
            f.source
            for f in files
            if value in (f.source, f.course) or f.source.rsplit("/", 1)[-1].endswith(value)
        ]
        if not matches:
            raise ToolError(f"Unknown source: {value}. Call list_sources for the file names.")
        resolved.extend(m for m in matches if m not in resolved)
    return resolved


def _add_hits(ctx: ToolContext, hits: list[Hit]) -> tuple[str, list[int]]:
    """Dodaje wyniki wyszukiwania do zebranych fragmentów; tekst dla modelu i numery."""
    shown = set(range(1, len(ctx.seen.hits) + 1))
    numbers, skipped = ctx.seen.add(hits)
    text = ctx.seen.format(numbers, shown) if numbers else "No results."
    if skipped:
        text += f"\n\nFragment limit reached ({ctx.seen.max_fragments}). Reply DONE."
    return text, numbers


def _query(query: Any) -> str:
    if not isinstance(query, str) or not query.strip():
        raise ToolError('This tool needs a non-empty "query" string.')
    return query


def auto_search_docs(
    ctx: ToolContext, query: Any, k: Any = None, sources: Any = None
) -> tuple[str, list[int]]:
    """Narzędzie `search_docs` (autonomous): retrieval jak w RAG, opcjonalnie w wybranych plikach."""
    query = _query(query)
    try:
        k = ctx.settings.top_k if k is None else max(1, min(int(k), AUTONOMOUS_MAX_K))
    except (TypeError, ValueError):
        raise ToolError(f'"k" must be an integer from 1 to {AUTONOMOUS_MAX_K}.') from None
    files = resolve_sources(sources, ctx.catalog()) if sources else None
    filters = {"source": files} if files else None
    hits = retrieve(query, ctx.settings, k=k, collection=ctx.collection, filters=filters)
    return _add_hits(ctx, hits)


def keyword_search(ctx: ToolContext, query: Any, sources: Any = None) -> tuple[str, list[int]]:
    """Narzędzie `keyword_search`: samo BM25 (bez embeddingów i rerankingu), top `TOP_K`."""
    query = _query(query)
    files = resolve_sources(sources, ctx.catalog()) if sources else None
    query_filter = build_filter({"source": files} if files else None)
    collection = ctx.collection or ctx.settings.collection
    hits = bm25_search(query, ctx.settings, collection, ctx.settings.top_k, query_filter)
    return _add_hits(ctx, hits)


def read_source(ctx: ToolContext, n: Any) -> tuple[str, list[int]]:
    """Narzędzie `read_source`: cała sekcja / strona, z której pochodzi fragment [n]."""
    n = fragment_number(n, ctx.seen)
    hit = ctx.seen.hits[n - 1]
    if hit.metadata.get("block"):
        return f"Fragment [{n}] is already a whole section.", []
    block = read_block(hit, ctx.settings, ctx.collection)
    if block is None:
        return f"The source of fragment [{n}] was not found.", []
    note = ""
    if len(block.text) > READ_SOURCE_MAX_CHARS:
        block.text = block.text[:READ_SOURCE_MAX_CHARS]
        block.metadata["length"] = len(block.text)
        note = "\n(the section is longer; only its beginning is shown)"
    text, numbers = _add_hits(ctx, [block])
    return text + note, numbers


def list_sources(ctx: ToolContext, course: Any = None) -> tuple[str, list[int]]:
    """Narzędzie `list_sources`: kursy i pliki z tytułami wykładów (nie dodaje fragmentów)."""
    files = ctx.catalog()
    courses = sorted({f.course for f in files})
    if course not in (None, ""):
        if course not in courses:
            raise ToolError(f"Unknown course: {course}. Courses: {', '.join(courses)}.")
        files = [f for f in files if f.course == course]
    lines = ["Files (use these names in the sources argument):"]
    lines += [f"- {f.source}: {f.title}" for f in files]
    return "\n".join(lines), []


# Narzędzie: funkcja(ctx, **argumenty), argumenty wymagane, argumenty opcjonalne.
ToolSpec = tuple[Callable[..., tuple[str, list[int]]], set[str], set[str]]

ASSISTED_SPECS: dict[str, ToolSpec] = {
    "search_docs": (
        lambda ctx, **a: search_docs(ctx.settings, ctx.seen, **a, collection=ctx.collection),
        {"query"},
        set(),
    ),
    "read_next": (
        lambda ctx, **a: read_next(ctx.settings, ctx.seen, **a, collection=ctx.collection),
        {"n"},
        set(),
    ),
}
AUTONOMOUS_SPECS: dict[str, ToolSpec] = {
    "search_docs": (auto_search_docs, {"query"}, {"k", "sources"}),
    "keyword_search": (keyword_search, {"query"}, {"sources"}),
    "read_source": (read_source, {"n"}, set()),
    "list_sources": (list_sources, set(), {"course"}),
}


def call_tool(
    settings: Settings,
    seen: SeenFragments,
    name: str,
    raw_args: str | None,
    collection: str | None = None,
    specs: dict[str, ToolSpec] | None = None,
    examples: str = TOOL_EXAMPLES,
    ctx: ToolContext | None = None,
) -> AgentStep:
    """Wykonuje jedno wywołanie narzędzia; błąd zamienia na krok z opisem zamiast wyjątku."""
    specs = specs or ASSISTED_SPECS
    ctx = ctx or ToolContext(settings, seen, collection)
    args: dict[str, Any] = {}
    try:
        args = parse_arguments(raw_args)
        if name not in specs:
            raise ToolError(f"Unknown tool: {name}. Available tools: {', '.join(specs)}.")
        tool, required, optional = specs[name]
        unknown = set(args) - required - optional
        if unknown:
            raise ToolError(f"Unknown arguments: {', '.join(sorted(unknown))}.")
        missing = required - set(args)
        if missing:
            raise ToolError(f"Missing argument: {', '.join(sorted(missing))}.")
        key = json.dumps([name, args], sort_keys=True)
        if key in ctx.done:  # małe modele powtarzają identyczne wywołanie
            previous = ", ".join(f"[{n}]" for n in ctx.done[key]) or "no fragments"
            result = f"You already made this call; its results are {previous}. Do not repeat it."
            return AgentStep("tool_call", result, {"name": name, **args, "repeated": True}, [])
        result, numbers = tool(ctx, **args)
        ctx.done[key] = numbers
        return AgentStep("tool_call", result, {"name": name, **args}, numbers)
    except ToolError as err:
        details = {"name": name, **args} if args else {"name": name, "raw": raw_args}
        message = f"Error: {err} Example: {examples}."
        return AgentStep("tool_call", message, details, error=str(err))


def run_agent(
    question: str,
    settings: Settings,
    max_rounds: int | None = None,
    on_step: Callable[[AgentStep], None] | None = None,
    client: OpenAI | None = None,
    collection: str | None = None,
) -> AgentResult:
    """Uruchamia agenta (retrieval, pętla narzędzi, odpowiedź końcowa); kroki przekazuje do `on_step`.

    Tryb z `AGENT_MODE`: `assisted` (startowy retrieval jak w RAG) albo `autonomous` (bez niego).
    """
    client = client or llm_client(settings)
    autonomous = settings.agent_mode == "autonomous"
    default_rounds = (
        settings.agent_autonomous_max_rounds if autonomous else settings.agent_max_rounds
    )
    max_rounds = max_rounds or default_rounds
    seen = SeenFragments(settings.agent_max_fragments)
    ctx = ToolContext(settings, seen, collection)
    steps: list[AgentStep] = []
    tool_s = llm_s = 0.0

    def record(step: AgentStep) -> None:
        steps.append(step)
        if on_step:
            on_step(step)

    if autonomous:
        # 1'. Bez startowego retrievalu – model sam decyduje, czego i gdzie szukać.
        specs, tools, examples = AUTONOMOUS_SPECS, AUTONOMOUS_TOOLS, AUTONOMOUS_EXAMPLES
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": AUTONOMOUS_PROMPT},
            {"role": "user", "content": f"Question: {question}"},
        ]
    else:
        # 1. Startowy retrieval – ten sam co w zwykłym RAG (`generate.answer_question`).
        specs, tools, examples = ASSISTED_SPECS, TOOLS, TOOL_EXAMPLES
        t0 = time.perf_counter()
        hits = retrieve(question, settings, k=settings.top_k, collection=collection)
        numbers, _ = seen.add(hits)
        tool_s = time.perf_counter() - t0
        context = seen.format(numbers) if numbers else "No fragments found."
        start = {"name": "search_docs", "query": question, "auto": True}
        record(AgentStep("tool_call", context, start, numbers))
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Question: {question}\n\nFragments:\n{context}"},
        ]

    # 2. Pętla narzędzi.
    for _ in range(max_rounds):
        t0 = time.perf_counter()
        response = client.chat.completions.create(
            **chat_kwargs(settings),
            messages=messages,
            tools=tools,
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
                settings,
                seen,
                call.function.name,
                call.function.arguments,
                collection,
                specs=specs,
                examples=examples,
                ctx=ctx,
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
