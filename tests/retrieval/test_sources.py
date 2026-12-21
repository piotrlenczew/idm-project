"""Spis plików, sklejanie bloków z chunków i filtr po liście plików (bez sieci)."""

from qdrant_client import QdrantClient, models

from rag.config import load_settings
from rag.indexing.chunking import Block, chunk_blocks
from rag.retrieval import sources
from rag.retrieval.retrieve import Hit, build_filter


def test_source_title_from_markdown_front_matter_and_pdf_slide():
    md = '---\nlayout: lecture\ntitle: "Version Control and Git"\ndescription: >\n'
    assert sources.source_title("ms/version-control.md", md) == "Version Control and Git"
    pdf = "UNDERSTANDING\nPROGRAM\nEFFICIENCY: 1\n(download slides and .py files)\n6.0001 LECTURE"
    assert sources.source_title("mit/Lec10.pdf", pdf) == "UNDERSTANDING PROGRAM EFFICIENCY: 1"


def test_assemble_block_restores_text_from_overlapping_chunks():
    text = " ".join(f"word{i}" for i in range(400))
    block = Block(text, {"source": "a.md", "section": "S", "source_ids": ["a.md#S"]})
    chunks = chunk_blocks([block], "recursive", 200, 50)
    assert len(chunks) > 2
    hits = [Hit(c.text, 0.0, c.metadata) for c in reversed(chunks)]  # kolejność nie ma znaczenia
    assert sources.assemble_block(hits) == text


def test_build_filter_list_means_any_of_values():
    query_filter = build_filter({"source": ["a.md", "b.pdf"], "chunking": "recursive"})
    any_match, value_match = (c.match for c in query_filter.must)
    assert isinstance(any_match, models.MatchAny) and any_match.any == ["a.md", "b.pdf"]
    assert isinstance(value_match, models.MatchValue)


def test_catalog_and_read_block_on_qdrant_in_memory(monkeypatch):
    client = QdrantClient(":memory:")
    client.create_collection("docs", vectors_config={})
    payloads = [
        {
            "text": 'title: "Git"\n## Basics',
            "source": "ms/git.md",
            "chunk_index": 0,
            "source_ids": ["ms/git.md#"],
            "chunking": "recursive",
            "start": 0,
        },
        {
            "text": "one two three",
            "source": "ms/git.md",
            "chunk_index": 1,
            "source_ids": ["ms/git.md#Basics"],
            "chunking": "recursive",
            "start": 0,
        },
        {
            "text": "three four",
            "source": "ms/git.md",
            "chunk_index": 2,
            "source_ids": ["ms/git.md#Basics"],
            "chunking": "recursive",
            "start": 8,
        },
        {
            "text": "LOOPS\n(download slides)",
            "source": "mit/Lec2.pdf",
            "chunk_index": 0,
            "source_ids": ["mit/Lec2.pdf#p1"],
            "chunking": "recursive",
            "start": 0,
        },
    ]
    client.upsert(
        "docs", [models.PointStruct(id=i, vector={}, payload=p) for i, p in enumerate(payloads)]
    )
    monkeypatch.setattr(sources, "get_client", lambda url: client)
    settings = load_settings(env_file=None)

    files = sources.catalog(settings, "docs")
    assert [(f.source, f.title, f.course) for f in files] == [
        ("mit/Lec2.pdf", "LOOPS", "mit"),
        ("ms/git.md", "Git", "ms"),
    ]
    meta = {k: v for k, v in payloads[2].items() if k != "text"}
    block = sources.read_block(Hit("three four", 1.0, meta), settings, "docs")
    assert block.text == "one two three four"
    assert block.metadata["block"] and "chunk_index" not in block.metadata
    assert block.id == "block:ms/git.md#Basics"
