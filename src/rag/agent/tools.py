"""Wspólna część narzędzi: kontekst wywołania, walidacja argumentów i wykonanie wywołania.

Błędne wywołanie (zły JSON, nieznane narzędzie lub argument, zły numer fragmentu) nie przerywa
pętli: opis błędu z przykładem poprawnego wywołania wraca do modelu jako wynik narzędzia.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from rag.agent.state import AgentStep, SeenFragments
from rag.config import Settings
from rag.retrieval.retrieve import Hit
from rag.retrieval.sources import SourceInfo


class ToolError(ValueError):
    """Błędne wywołanie narzędzia – opis wraca do modelu jako wynik narzędzia, pętla trwa dalej."""


@dataclass
class ToolContext:
    """Stan narzędzi w obrębie jednego pytania."""

    settings: Settings
    seen: SeenFragments
    collection: str | None = None
    # Spis plików (tryb autonomous) – pobierany raz, przy pierwszej potrzebie.
    catalog: list[SourceInfo] | None = None
    # Wykonane wywołania (nazwa + argumenty) → numery wyników; powtórka nie robi retrievalu.
    done: dict[str, list[int]] = field(default_factory=dict)


# Narzędzie: funkcja(ctx, **argumenty) → (tekst dla modelu, numery fragmentów),
# argumenty wymagane, argumenty opcjonalne.
ToolSpec = tuple[Callable[..., tuple[str, list[int]]], set[str], set[str]]


def parse_arguments(raw: str | None) -> dict[str, Any]:
    """Argumenty wywołania narzędzia z JSON-a; błędny JSON → `ToolError` z opisem dla modelu."""
    try:
        args = json.loads(raw or "{}")
    except json.JSONDecodeError as err:
        raise ToolError(f"Arguments are not valid JSON ({err.msg}).") from None
    if not isinstance(args, dict):
        raise ToolError("Arguments must be a JSON object.")
    return args


def query_argument(query: Any) -> str:
    """Argument `query`: niepusty tekst, inaczej `ToolError`."""
    if not isinstance(query, str) or not query.strip():
        raise ToolError('This tool needs a non-empty "query" string.')
    return query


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


def add_hits(ctx: ToolContext, hits: list[Hit]) -> tuple[str, list[int]]:
    """Dodaje wyniki wyszukiwania do zebranych fragmentów; tekst dla modelu i numery."""
    shown = set(range(1, len(ctx.seen.hits) + 1))
    numbers, skipped = ctx.seen.add(hits)
    text = ctx.seen.format(numbers, shown) if numbers else "No results."
    if skipped:
        text += f"\n\nFragment limit reached ({ctx.seen.max_fragments}). Reply DONE."
    return text, numbers


def call_tool(
    ctx: ToolContext, specs: dict[str, ToolSpec], name: str, raw_args: str | None, examples: str
) -> AgentStep:
    """Wykonuje jedno wywołanie narzędzia; błąd zamienia na krok z opisem zamiast wyjątku."""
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
