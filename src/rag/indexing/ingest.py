"""Ingest: wczytanie plików PDF/MD/TXT → normalizacja → chunking → embedding → Qdrant.

Każdy loader zwraca listę `Block` – fragmentów dokumentu z metadanymi (strona dla PDF,
sekcja dla Markdowna). Chunking dzieli bloki dalej, zachowując ich metadane.
"""

from __future__ import annotations

import logging
import time
from collections import Counter
from pathlib import Path
from typing import Any

import marko
from marko import block
from pypdf import PdfReader

from rag.config import Settings, get_settings
from rag.indexing.chunking import Block, Chunk, chunk_blocks, drop_duplicate_blocks
from rag.indexing.normalize import (
    basic_clean,
    fix_ligatures,
    join_split_words,
    learn_ligature_map,
    word_counts,
)
from rag.retrieval import bm25
from rag.retrieval.embeddings import embed_documents
from rag.retrieval.store import ensure_collection, get_client, upsert_chunks

log = logging.getLogger(__name__)

SUPPORTED_SUFFIXES = (".pdf", ".md", ".txt")


# --------------------------------------------------------------------------- loaders


def source_name(path: Path) -> str:
    """Nazwa źródła: ścieżka względem `DATA_DIR` (np. `mit-6-0001/MIT6_0001F16_Lec1.pdf`).

    Dzięki temu pliki o tej samej nazwie w różnych podkatalogach się nie mylą. Pliki spoza
    `DATA_DIR` (np. `data/sample`) dostają samą nazwę.
    """
    root = Path(get_settings().data_dir).resolve()
    path = path.resolve()
    return path.relative_to(root).as_posix() if path.is_relative_to(root) else path.name


def load_pdf(path: Path) -> list[Block]:
    """Jeden blok na stronę; `page` liczymy od 1 (tak jak w czytniku PDF)."""
    reader = PdfReader(path)
    return [
        Block(text=page.extract_text() or "", metadata={"source": source_name(path), "page": i})
        for i, page in enumerate(reader.pages, start=1)
    ]


def load_markdown(path: Path) -> list[Block]:
    """Jeden blok na sekcję; `section` = tekst najbliższego nagłówka."""
    text = path.read_text(encoding="utf-8")
    source = source_name(path)
    blocks: list[Block] = []
    headings = [
        e.source_span
        for e in marko.parse(text).children
        if isinstance(e, block.Heading) and e.source_span
    ]
    if not headings or headings[0][0] > 0:
        intro = text[: headings[0][0]] if headings else text
        if intro.strip():
            blocks.append(Block(intro, {"source": source, "section": ""}))
    seen: Counter[str] = Counter()
    for i, (start, heading_end) in enumerate(headings):
        end = headings[i + 1][0] if i + 1 < len(headings) else len(text)
        title = text[start:heading_end].strip().lstrip("#").strip()
        # Powtórzony nagłówek dostaje numer („Debugging (2)”), żeby `source_ids` były jednoznaczne.
        seen[title] += 1
        section = title if seen[title] == 1 else f"{title} ({seen[title]})"
        blocks.append(Block(text[start:end], {"source": source, "section": section}))
    return blocks


def load_text(path: Path) -> list[Block]:
    """Cały plik TXT jako jeden blok."""
    return [Block(path.read_text(encoding="utf-8"), {"source": source_name(path)})]


def load_file(path: Path) -> list[Block]:
    """Wybiera loader po rozszerzeniu pliku."""
    loaders = {".pdf": load_pdf, ".md": load_markdown, ".txt": load_text}
    return loaders[path.suffix.lower()](path)


def discover_files(paths: list[Path]) -> list[Path]:
    """Rozwija katalogi do listy obsługiwanych plików (rekurencyjnie, posortowane)."""
    files: list[Path] = []
    for p in paths:
        if p.is_dir():
            files += sorted(f for f in p.rglob("*") if f.suffix.lower() in SUPPORTED_SUFFIXES)
        elif p.exists():
            files.append(p)
        else:
            log.warning("Pomijam brakujący plik: %s", p)
    return files


# --------------------------------------------------------------------------- pipeline


def source_ids_for(metadata: dict[str, Any]) -> list[str]:
    """Stabilne identyfikatory źródła, NIEZALEŻNE od strategii chunkingu.

    Złoty zbiór (eval/) odwołuje się do nich, więc recall@k można porównywać między
    strategiami chunkingu. Format: `plik.pdf#p3`, `plik.md#Nazwa sekcji`, `plik.txt`, gdzie `plik`
    to `source_name` (np. `mit-6-0001/MIT6_0001F16_Lec1.pdf#p3`).
    """
    source = metadata["source"]
    if "page" in metadata:
        return [f"{source}#p{metadata['page']}"]
    if metadata.get("section"):
        return [f"{source}#{metadata['section']}"]
    return [source]


def corpus_vocab(blocks: list[Block]) -> Counter[str]:
    """Słownik (licznik słów, lowercase) z całego korpusu po `basic_clean` – do naprawy ligatur."""
    return word_counts("\n".join(basic_clean(b.text) for b in blocks))


def normalize_blocks(
    blocks: list[Block], ligature_vocab: Counter[str] | None = None
) -> list[Block]:
    """Normalizuje tekst bloków jednego dokumentu.

    Słownik do sklejania słów liczymy z całego dokumentu. Z `ligature_vocab` (słownik korpusu,
    `corpus_vocab`) w PDF-ach naprawiamy też zepsute ligatury – przed sklejaniem słów, żeby
    słownik dokumentu był już naprawiony.
    """
    cleaned = [basic_clean(b.text) for b in blocks]
    if ligature_vocab is not None and blocks and "page" in blocks[0].metadata:
        mapping = learn_ligature_map("\n".join(cleaned), ligature_vocab)
        if mapping:
            log.info("%s: ligatury %s", blocks[0].metadata["source"], mapping)
        cleaned = [fix_ligatures(text, mapping, ligature_vocab) for text in cleaned]
    vocab: Counter[str] = word_counts("\n".join(cleaned))
    return [
        Block(join_split_words(text, vocab), b.metadata)
        for text, b in zip(cleaned, blocks, strict=True)
        if text
    ]


def load_corpus(paths: list[Path], fix_pdf_ligatures: bool) -> list[tuple[Path, list[Block]]]:
    """Wczytuje i normalizuje pliki; zwraca pary (plik, bloki po normalizacji).

    Naprawa ligatur potrzebuje słownika z CAŁEGO korpusu (słowo zepsute w jednym PDF-ie bywa
    poprawne w innym pliku), dlatego najpierw wczytujemy wszystkie pliki, a potem normalizujemy.
    """
    files = [(path, load_file(path)) for path in discover_files(paths)]
    vocab = corpus_vocab([b for _, blocks in files for b in blocks]) if fix_pdf_ligatures else None
    return [(path, normalize_blocks(blocks, vocab)) for path, blocks in files]


def build_chunks(paths: list[Path], settings: Settings, strategy: str | None = None) -> list[Chunk]:
    """Wczytuje pliki i zwraca chunki gotowe do embeddingu (bez wywołań sieciowych)."""
    strategy = strategy or settings.chunking
    chunks: list[Chunk] = []
    seen: set[str] = set()
    for path, all_blocks in load_corpus(paths, settings.fix_pdf_ligatures):
        blocks = drop_duplicate_blocks(all_blocks, seen)
        if len(blocks) < len(all_blocks):
            log.info(
                "%s: pominięto %d powtórzonych bloków", path.name, len(all_blocks) - len(blocks)
            )
        for b in blocks:
            b.metadata["source_ids"] = source_ids_for(b.metadata)
        file_chunks = chunk_blocks(
            blocks, strategy, size=settings.chunk_size, overlap=settings.chunk_overlap
        )
        log.info(
            "%s: %d bloków → %d chunków (%s)", path.name, len(blocks), len(file_chunks), strategy
        )
        chunks += file_chunks
    return chunks


def ingest(
    paths: list[Path],
    settings: Settings,
    strategy: str | None = None,
    collection: str | None = None,
    recreate: bool = False,
) -> dict[str, Any]:
    """Pełny ingest. Zwraca statystyki (liczba chunków, czasy etapów)."""
    collection = collection or settings.collection
    t0 = time.perf_counter()
    chunks = build_chunks(paths, settings, strategy)
    if not chunks:
        raise RuntimeError(f"Brak dokumentów do zaindeksowania w: {[str(p) for p in paths]}")
    t1 = time.perf_counter()
    texts = [c.text for c in chunks]
    vectors = embed_documents(texts, settings)
    # avgdl liczymy z chunków tego ingestu – przy ingeście całego korpusu to średnia korpusu.
    avg_len = bm25.average_length(texts)
    sparse_vectors = [bm25.document_vector(t, avg_len) for t in texts]
    t2 = time.perf_counter()
    client = get_client(settings.qdrant_url)
    ensure_collection(client, collection, dim=len(vectors[0]), recreate=recreate)
    upsert_chunks(
        client, collection, chunks, vectors, settings.embed_model, sparse_vectors=sparse_vectors
    )
    t3 = time.perf_counter()
    return {
        "collection": collection,
        "chunks": len(chunks),
        "files": len({c.metadata["source"] for c in chunks}),
        "embed_s": round(t2 - t1, 2),
        "total_s": round(t3 - t0, 2),
    }
