"""Stan agenta w obrębie jednego pytania: kroki, wynik i zebrane fragmenty z numerami."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from rag.generation.generate import RagResult
from rag.retrieval.retrieve import Hit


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
