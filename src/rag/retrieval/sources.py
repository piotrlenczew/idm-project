"""Spis plików w kolekcji i całe bloki (sekcja Markdowna / strona PDF) – dla narzędzi agenta.

Oba wyniki składamy z payloadu chunków w Qdrancie (bez czytania plików z dysku), więc działają
na tym samym indeksie co retrieval:
- `catalog()` – pliki z tytułem wykładu (z pierwszego chunka pliku), pogrupowane po kursie,
- `read_block()` – tekst całego bloku, z którego pochodzi chunk, sklejony z chunków po `start`
  (chunk to `block.text[start:start + length]`, sąsiednie chunki nakładają się o overlap).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from qdrant_client import models

from rag.config import Settings
from rag.retrieval.retrieve import Hit
from rag.retrieval.store import get_client

# Tytuł wykładu w Markdownie: pole `title:` w front matter (`title: "Version Control and Git"`).
_MD_TITLE = re.compile(r'^title:\s*"?(.+?)"?\s*$', re.MULTILINE)


@dataclass(frozen=True)
class SourceInfo:
    """Plik w kolekcji: ścieżka względem `DATA_DIR` (pole `source`) i tytuł wykładu."""

    source: str
    title: str

    @property
    def course(self) -> str:
        """Kurs = pierwszy katalog ścieżki (`missing-semester`, `mit-6-0001`)."""
        return self.source.split("/", 1)[0] if "/" in self.source else ""


def source_title(source: str, text: str) -> str:
    """Tytuł wykładu z tekstu pierwszego chunka pliku.

    Markdown: `title:` z front matter. PDF: linie pierwszego slajdu przed „(download slides…”.
    """
    if source.endswith(".md"):
        match = _MD_TITLE.search(text)
        if match:
            return match.group(1).strip()
    head = text.split("(download", 1)[0]
    title = " ".join(line.strip() for line in head.splitlines() if line.strip())
    return title[:80] or source


def _scroll(settings: Settings, collection: str, conditions: list[models.Condition]) -> list:
    """Wszystkie punkty spełniające warunki (z payloadem, bez wektorów)."""
    client = get_client(settings.qdrant_url)
    points, offset = [], None
    while True:
        batch, offset = client.scroll(
            collection_name=collection,
            scroll_filter=models.Filter(must=conditions),
            limit=256,
            offset=offset,
            with_payload=True,
            with_vectors=False,
        )
        points.extend(batch)
        if offset is None:
            return points


def _match(key: str, value: object) -> models.FieldCondition:
    return models.FieldCondition(key=key, match=models.MatchValue(value=value))


def catalog(settings: Settings, collection: str | None = None) -> list[SourceInfo]:
    """Pliki w kolekcji (posortowane po ścieżce) z tytułami z pierwszego chunka."""
    collection = collection or settings.collection
    points = _scroll(settings, collection, [_match("chunk_index", 0)])
    titles: dict[str, str] = {}
    for point in points:
        payload = point.payload or {}
        source = str(payload.get("source", ""))
        if source and source not in titles:
            titles[source] = source_title(source, str(payload.get("text", "")))
    return [SourceInfo(source, titles[source]) for source in sorted(titles)]


def assemble_block(chunks: list[Hit]) -> str:
    """Skleja tekst bloku z jego chunków: po `start`, bez powtórzonego overlapu."""
    text, end = "", 0
    for chunk in sorted(chunks, key=lambda c: c.metadata.get("start") or 0):
        start = chunk.metadata.get("start")
        if start is None or start > end:  # brak położenia albo luka – doklejamy całość
            text += ("\n" if text else "") + chunk.text
        else:
            text += chunk.text[end - start :]
        end = max(end, (start or 0) + len(chunk.text))
    return text


def read_block(hit: Hit, settings: Settings, collection: str | None = None) -> Hit | None:
    """Cały blok (sekcja / strona), z którego pochodzi `hit`, jako jeden fragment."""
    if not hit.source_ids:
        return None
    source_id = hit.source_ids[0]
    conditions: list[models.Condition] = [_match("source_ids", source_id)]
    if hit.metadata.get("chunking"):
        conditions.append(_match("chunking", hit.metadata["chunking"]))
    points = _scroll(settings, collection or settings.collection, conditions)
    if not points:
        return None
    chunks = []
    for point in points:
        payload = dict(point.payload or {})
        chunks.append(Hit(payload.pop("text", ""), 0.0, payload, id=str(point.id)))
    text = assemble_block(chunks)
    # Bez `chunk_index`: blok to nie chunk (np. `read_next` nie ma po nim następnika).
    metadata = {k: v for k, v in chunks[0].metadata.items() if k != "chunk_index"}
    metadata |= {"start": 0, "length": len(text), "block": True}
    return Hit(text=text, score=0.0, metadata=metadata, id=f"block:{source_id}")
