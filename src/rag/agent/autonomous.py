"""Tryb `autonomous`: bez startowego retrievalu – model dostaje samo pytanie i sam szuka fragmentów.

Narzędzia (plan z docs/e1-baseline.md, „Zadanie agenta w E3”):
    - `search_docs(query, k?, sources?)` – retrieval jak w RAG, opcjonalnie tylko w wybranych plikach
      albo kursie (filtr po polu `source`; nazwy z `list_sources`),
    - `keyword_search(query, sources?)` – samo BM25 (dokładne słowa: komendy, flagi, nazwy),
    - `read_source(n)` – cała sekcja / strona PDF, z której pochodzi fragment [n],
    - `list_sources(course?)` – spis kursów i plików z tytułami wykładów.
Limit rund: `AGENT_AUTONOMOUS_MAX_ROUNDS`. Gdy agent nic nie znajdzie, odpowiedź końcowa dostaje
pusty kontekst (model odmawia) – bez awaryjnego retrievalu pytaniem, żeby wynik pokazywał, jak
model szuka sam.
"""

from __future__ import annotations

from typing import Any

from rag.agent.tools import (
    ToolContext,
    ToolError,
    ToolSpec,
    add_hits,
    fragment_number,
    query_argument,
)
from rag.retrieval.retrieve import bm25_search, build_filter, retrieve
from rag.retrieval.sources import SourceInfo, catalog, read_block

PROMPT = """You find the fragments of course materials needed to answer a question.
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
TOOLS: list[dict[str, Any]] = [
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
EXAMPLES = 'search_docs({"query": "git rebase"}) or read_source({"n": 2})'
MAX_K = 6  # fragmentów na jedno search_docs
READ_SOURCE_MAX_CHARS = 2500  # dłuższa sekcja jest ucinana (okno kontekstu)


def files(ctx: ToolContext) -> list[SourceInfo]:
    """Pliki w kolekcji (z `sources.catalog`, pobierane raz na pytanie)."""
    if ctx.catalog is None:
        ctx.catalog = catalog(ctx.settings, ctx.collection)
    return ctx.catalog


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


def search_docs(
    ctx: ToolContext, query: Any, k: Any = None, sources: Any = None
) -> tuple[str, list[int]]:
    """Narzędzie `search_docs`: retrieval jak w RAG, opcjonalnie w wybranych plikach."""
    query = query_argument(query)
    try:
        k = ctx.settings.top_k if k is None else max(1, min(int(k), MAX_K))
    except (TypeError, ValueError):
        raise ToolError(f'"k" must be an integer from 1 to {MAX_K}.') from None
    selected = resolve_sources(sources, files(ctx)) if sources else None
    filters = {"source": selected} if selected else None
    hits = retrieve(query, ctx.settings, k=k, collection=ctx.collection, filters=filters)
    return add_hits(ctx, hits)


def keyword_search(ctx: ToolContext, query: Any, sources: Any = None) -> tuple[str, list[int]]:
    """Narzędzie `keyword_search`: samo BM25 (bez embeddingów i rerankingu), top `TOP_K`."""
    query = query_argument(query)
    selected = resolve_sources(sources, files(ctx)) if sources else None
    query_filter = build_filter({"source": selected} if selected else None)
    collection = ctx.collection or ctx.settings.collection
    hits = bm25_search(query, ctx.settings, collection, ctx.settings.top_k, query_filter)
    return add_hits(ctx, hits)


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
    text, numbers = add_hits(ctx, [block])
    return text + note, numbers


def list_sources(ctx: ToolContext, course: Any = None) -> tuple[str, list[int]]:
    """Narzędzie `list_sources`: kursy i pliki z tytułami wykładów (nie dodaje fragmentów)."""
    listed = files(ctx)
    courses = sorted({f.course for f in listed})
    if course not in (None, ""):
        if course not in courses:
            raise ToolError(f"Unknown course: {course}. Courses: {', '.join(courses)}.")
        listed = [f for f in listed if f.course == course]
    lines = ["Files (use these names in the sources argument):"]
    lines += [f"- {f.source}: {f.title}" for f in listed]
    return "\n".join(lines), []


SPECS: dict[str, ToolSpec] = {
    "search_docs": (search_docs, {"query"}, {"k", "sources"}),
    "keyword_search": (keyword_search, {"query"}, {"sources"}),
    "read_source": (read_source, {"n"}, set()),
    "list_sources": (list_sources, set(), {"course"}),
}
