"""Testy BM25, fuzji RRF i rerankingu – Qdrant `:memory:`, atrapy embeddingu i cross-encodera."""

from dataclasses import replace

import pytest

from rag.config import load_settings
from rag.indexing.chunking import Chunk
from rag.retrieval import bm25, rerank, retrieve
from rag.retrieval.retrieve import Hit, rrf_fuse
from rag.retrieval.store import ensure_collection, get_client, upsert_chunks

TEXTS = [
    "Use git stash to save uncommitted changes and git stash pop to restore them.",
    "A branch in version control is a pointer to a commit.",
    "Compile with -fsanitize=thread to find data races in multithreaded programs.",
]
# Atrapa embeddingów: zapytanie zawsze najbliżej chunka 1 (o gałęziach).
VECTORS = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
QUERY_VECTOR = [0.1, 1.0, 0.2]


def test_tokenize_splits_commands_and_flags():
    assert bm25.tokenize("Run `git stash` with -fsanitize=thread") == [
        "run",
        "git",
        "stash",
        "with",
        "fsanitize",
        "thread",
    ]


def test_term_index_is_stable_u32():
    assert bm25.term_index("stash") == bm25.term_index("stash")
    assert 0 <= bm25.term_index("stash") < 2**32


def test_document_vector_saturates_and_normalizes_length():
    once = bm25.document_vector("stash", avg_len=1.0)
    many = bm25.document_vector("stash stash stash stash", avg_len=1.0)
    long_doc = bm25.document_vector("stash " + "word " * 20, avg_len=1.0)
    # Więcej wystąpień → wyżej, ale poniżej k1 + 1 (nasycenie tf).
    assert once.values[0] < many.values[0] < bm25.K1 + 1
    # Ten sam term w dłuższym dokumencie waży mniej.
    i = long_doc.indices.index(bm25.term_index("stash"))
    assert long_doc.values[i] < once.values[0]


def test_query_vector_ignores_repetitions():
    vector = bm25.query_vector("stash stash pop")
    assert len(vector.indices) == 2
    assert vector.values == [1.0, 1.0]


def test_rrf_prefers_hits_present_in_both_lists():
    a, b, c = (Hit(t, 0.0, {}, id=t) for t in "abc")
    fused = rrf_fuse([[a, b], [c, b]], n=3)
    assert [h.id for h in fused] == ["b", "a", "c"]
    assert fused[0].score == pytest.approx(1 / 62 + 1 / 62)


@pytest.fixture
def settings(monkeypatch):
    """Kolekcja z 3 chunkami w Qdrancie w pamięci; embedding zapytania to atrapa."""
    s = replace(
        load_settings(env_file=None),
        qdrant_url=":memory:",
        collection="test_retrieve",
        embed_model="fake-embed",
        retrieval="dense",
        rerank_model="",
        retrieval_candidates=20,
    )
    client = get_client(s.qdrant_url)
    chunks = [
        Chunk(t, {"source": "notes.md", "chunk_index": i, "source_ids": [f"notes.md#{i}"]})
        for i, t in enumerate(TEXTS)
    ]
    avg_len = bm25.average_length(TEXTS)
    sparse = [bm25.document_vector(t, avg_len) for t in TEXTS]
    ensure_collection(client, s.collection, dim=3, recreate=True)
    upsert_chunks(client, s.collection, chunks, VECTORS, s.embed_model, sparse)
    monkeypatch.setattr(retrieve, "embed_query", lambda query, settings: QUERY_VECTOR)
    return s


def test_dense_follows_embeddings(settings):
    hits = retrieve.retrieve("how do I stash changes?", settings, k=2)
    assert hits[0].source_ids == ["notes.md#1"]


def test_bm25_finds_exact_words(settings):
    s = replace(settings, retrieval="bm25")
    assert retrieve.retrieve("git stash", s, k=1)[0].source_ids == ["notes.md#0"]
    assert retrieve.retrieve("fsanitize", s, k=1)[0].source_ids == ["notes.md#2"]
    # Brak wspólnych słów → brak trafień (BM25 nie zwraca losowych chunków).
    assert retrieve.retrieve("pointer xyz", s, k=3)[0].source_ids == ["notes.md#1"]
    assert retrieve.retrieve("?!", s, k=3) == []


def test_hybrid_combines_both_lists(settings):
    s = replace(settings, retrieval="hybrid")
    hits = retrieve.retrieve("git stash", s, k=3)
    # Chunk 0 wygrywa BM25, chunk 1 – embedding; oba są w wynikach, każdy raz.
    ids = [h.source_ids[0] for h in hits]
    assert set(ids[:2]) == {"notes.md#0", "notes.md#1"}
    assert len(ids) == len(set(ids))


def test_rerank_reorders_candidates_and_cuts_to_k(settings, monkeypatch):
    class FakeCrossEncoder:
        def rerank(self, query, documents):
            return [10.0 if "fsanitize" in d else 0.0 for d in documents]

    monkeypatch.setattr(rerank, "cross_encoder", lambda name: FakeCrossEncoder())
    s = replace(settings, rerank_model="fake-reranker")
    hits = retrieve.retrieve("data races", s, k=1)
    assert [h.source_ids for h in hits] == [["notes.md#2"]]
    assert hits[0].score == 10.0


def test_missing_bm25_vector_has_clear_error(settings):
    from qdrant_client import models

    client = get_client(settings.qdrant_url)
    client.create_collection(
        "old_collection",
        vectors_config={"dense": models.VectorParams(size=3, distance=models.Distance.COSINE)},
    )
    s = replace(settings, retrieval="bm25", collection="old_collection")
    with pytest.raises(RuntimeError, match="--recreate"):
        retrieve.retrieve("git stash", s)


def test_next_chunk_follows_chunk_index_in_the_same_file(settings):
    first = retrieve.retrieve("how do I stash changes?", settings, k=3)
    by_index = {h.metadata["chunk_index"]: h for h in first}
    following = retrieve.next_chunk(by_index[0], settings)
    assert following is not None
    assert following.text == TEXTS[1]
    assert following.id == by_index[1].id  # ten sam punkt → agent rozpozna powtórzenie
    assert retrieve.next_chunk(by_index[2], settings) is None  # koniec pliku
