"""Tryb `assisted` (domyślny): agent startuje od zwykłego retrievalu i dobiera tylko to, czego brakuje.

Schemat:
    1. Retrieval pytaniem, jak w zwykłym RAG (top `TOP_K`) – fragmenty [1]…[TOP_K] (w `loop.py`).
    2. Model dostaje pytanie, te fragmenty i dwa narzędzia:
       - `search_docs(query)` – osobne wyszukiwanie części pytania, której fragmenty nie pokrywają,
       - `read_next(n)` – następny chunk po fragmencie [n] w tym samym pliku (dalszy ciąg tekstu
         albo następny slajd).
       Najwyżej `AGENT_MAX_ROUNDS` rund; odpowiedź tekstem (DONE) kończy zbieranie fragmentów.

Gdy model od razu kończy, odpowiedź końcowa dostaje dokładnie ten sam kontekst i prompt co RAG,
więc różnice względem RAG wynikają tylko z wywołań narzędzi.
"""

from __future__ import annotations

from typing import Any

from rag.agent.tools import ToolContext, ToolError, ToolSpec, add_hits, fragment_number
from rag.retrieval.retrieve import next_chunk, retrieve

# Prompt i opisy narzędzi po angielsku, bo materiały i zestaw testowy są po angielsku.
PROMPT = """You check whether the fragments found for a question are enough to answer it.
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
EXAMPLES = 'search_docs({"query": "git rebase"}) or read_next({"n": 2})'


def search_docs(ctx: ToolContext, query: Any) -> tuple[str, list[int]]:
    """Narzędzie `search_docs`: retrieval top `AGENT_SEARCH_K`; zwraca tekst i numery."""
    if not isinstance(query, str) or not query.strip():
        raise ToolError('search_docs needs a non-empty "query" string.')
    hits = retrieve(query, ctx.settings, k=ctx.settings.agent_search_k, collection=ctx.collection)
    return add_hits(ctx, hits)


def read_next(ctx: ToolContext, n: Any) -> tuple[str, list[int]]:
    """Narzędzie `read_next`: chunk po fragmencie [n] w tym samym pliku."""
    seen = ctx.seen
    n = fragment_number(n, seen)
    hit = next_chunk(seen.hits[n - 1], ctx.settings, ctx.collection)
    if hit is None:
        return f"Fragment [{n}] is the end of its document.", []
    shown = set(range(1, len(seen.hits) + 1))
    numbers, skipped = seen.add([hit])
    if skipped:
        return f"Fragment limit reached ({seen.max_fragments}). Reply DONE.", []
    return seen.format(numbers, shown), numbers


SPECS: dict[str, ToolSpec] = {
    "search_docs": (search_docs, {"query"}, set()),
    "read_next": (read_next, {"n"}, set()),
}
