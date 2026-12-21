"""Retrieval: zapytanie → top-k chunków z Qdranta.

Tryby (`RETRIEVAL`):
- `dense`  – najbliższe embeddingi (cosine similarity),
- `bm25`   – wyszukiwanie leksykalne (bag of words, `rag.retrieval.bm25`): dokładne słowa, komendy, flagi,
- `hybrid` – obie listy po `RETRIEVAL_CANDIDATES` kandydatów połączone fuzją RRF.
Opcjonalnie (`RERANK_MODEL`) cross-encoder przesortowuje kandydatów i zostawia top-k
(`rag.rerank`).

Tu są też miejsca do rozbudowy (TODO) – kolejne techniki poprawy retrievalu omawiane na kursie.
Każde TODO jest opisane: co zrobić, gdzie, jak sprawdzić efekt (`make eval`).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from qdrant_client import models

from rag.config import Settings
from rag.retrieval import bm25
from rag.retrieval.embeddings import embed_query
from rag.retrieval.rerank import rerank
from rag.retrieval.store import BM25, DENSE, get_chunk, get_client, search

# Stała w RRF: 1 / (RRF_K + pozycja). 60 to wartość z oryginalnej pracy (Cormack i in., 2009) –
# wygładza różnice między czołowymi pozycjami, więc liczy się zgodność obu list.
RRF_K = 60


@dataclass
class Hit:
    """Wynik retrievalu: chunk z metadanymi i wynikiem.

    `score` zależy od trybu: cosine similarity (`dense`), wynik BM25 (`bm25`), suma RRF
    (`hybrid`) albo wynik cross-encodera (po rerankingu). Porównywalny tylko w obrębie trybu.
    """

    text: str
    score: float
    metadata: dict[str, Any]
    id: str = ""  # id punktu w Qdrancie (klucz przy fuzji list)

    @property
    def source_ids(self) -> list[str]:
        return list(self.metadata.get("source_ids", []))

    def label(self) -> str:
        """Czytelna etykieta źródła, np. `regulamin.pdf, s. 3` albo `notatki.md › Chunking`."""
        m = self.metadata
        label = str(m.get("source", "?"))
        if m.get("page"):
            label += f", s. {m['page']}"
        if m.get("section"):
            label += f" › {m['section']}"
        return label


def retrieve(
    query: str,
    settings: Settings,
    k: int | None = None,
    collection: str | None = None,
    filters: dict[str, Any] | None = None,
) -> list[Hit]:
    """Zwraca top-k chunków dla zapytania (tryb `RETRIEVAL`, opcjonalnie z rerankingiem)."""
    k = k or settings.top_k
    collection = collection or settings.collection
    # Fuzja i reranking potrzebują szerszej puli kandydatów niż k.
    widen = settings.retrieval == "hybrid" or bool(settings.rerank_model)
    n = max(k, settings.retrieval_candidates) if widen else k
    query_filter = build_filter(filters)

    # TODO(query-rewriting): query = rewrite_query(query, settings)
    if settings.retrieval == "dense":
        hits = dense_search(query, settings, collection, n, query_filter)
    elif settings.retrieval == "bm25":
        hits = bm25_search(query, settings, collection, n, query_filter)
    else:
        hits = rrf_fuse(
            [
                dense_search(query, settings, collection, n, query_filter),
                bm25_search(query, settings, collection, n, query_filter),
            ],
            n,
        )
    if settings.rerank_model:
        hits = rerank(query, hits, k, settings.rerank_model)
    return hits[:k]


def next_chunk(hit: Hit, settings: Settings, collection: str | None = None) -> Hit | None:
    """Chunk, który w pliku następuje po `hit` (kolejność czytania), albo None na końcu pliku.

    `chunk_index` numeruje chunki w obrębie całego pliku, więc po ostatnim chunku strony PDF
    przychodzi pierwszy chunk następnej strony, a po ostatnim chunku sekcji – początek następnej.
    """
    m = hit.metadata
    if m.get("source") is None or m.get("chunk_index") is None:
        return None
    client = get_client(settings.qdrant_url)
    record = get_chunk(
        client,
        collection or settings.collection,
        m["source"],
        m["chunk_index"] + 1,
        m.get("chunking"),
    )
    if record is None:
        return None
    payload = dict(record.payload or {})
    text = payload.pop("text", "")
    return Hit(text=text, score=0.0, metadata=payload, id=str(record.id))


def dense_search(
    query: str,
    settings: Settings,
    collection: str,
    n: int,
    query_filter: models.Filter | None = None,
) -> list[Hit]:
    """Top-n chunków o embeddingu najbliższym embeddingowi zapytania."""
    client = get_client(settings.qdrant_url)
    vector = embed_query(query, settings)
    points = search(client, collection, vector, k=n, query_filter=query_filter, using=DENSE)
    hits = _to_hits(points)
    _check_embed_model(hits, settings)
    return hits


def bm25_search(
    query: str,
    settings: Settings,
    collection: str,
    n: int,
    query_filter: models.Filter | None = None,
) -> list[Hit]:
    """Top-n chunków według BM25 (bez embeddingu – tylko wspólne słowa z zapytaniem)."""
    vector = bm25.query_vector(query)
    if not vector.indices:  # pytanie bez słów (np. same znaki interpunkcyjne)
        return []
    client = get_client(settings.qdrant_url)
    points = search(client, collection, vector, k=n, query_filter=query_filter, using=BM25)
    return _to_hits(points)


def rrf_fuse(rankings: list[list[Hit]], n: int) -> list[Hit]:
    """Reciprocal Rank Fusion: score = Σ 1 / (RRF_K + pozycja) po listach, w których chunk jest.

    Łączy listy po pozycjach, a nie po wynikach – cosine similarity i BM25 mają różne skale.
    """
    fused: dict[str, Hit] = {}
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, hit in enumerate(ranking, start=1):
            fused.setdefault(hit.id, hit)
            scores[hit.id] = scores.get(hit.id, 0.0) + 1.0 / (RRF_K + rank)
    order = sorted(fused, key=lambda hit_id: scores[hit_id], reverse=True)[:n]
    return [Hit(fused[i].text, scores[i], fused[i].metadata, i) for i in order]


def _to_hits(points: list[models.ScoredPoint]) -> list[Hit]:
    hits = []
    for p in points:
        payload = dict(p.payload or {})
        text = payload.pop("text", "")
        hits.append(Hit(text=text, score=p.score, metadata=payload, id=str(p.id)))
    return hits


def _check_embed_model(hits: list[Hit], settings: Settings) -> None:
    """Wektory w kolekcji muszą pochodzić z TEGO SAMEGO modelu co embedding zapytania."""
    indexed_with = hits[0].metadata.get("embed_model") if hits else None
    if indexed_with and indexed_with != settings.embed_model:
        raise RuntimeError(
            f"Kolekcja zindeksowana modelem {indexed_with!r}, a EMBED_MODEL={settings.embed_model!r}. "
            "Embeddingi z różnych modeli są nieporównywalne – uruchom: make ingest ARGS=--recreate"
        )


# =============================================================================== TODO
# Poniższe funkcje są szkieletami do samodzielnej implementacji. Po każdej zmianie
# uruchom `make eval` i porównaj recall@k / MRR z wersją bazową (eval/results/).


def build_filter(filters: dict[str, Any] | None) -> models.Filter | None:
    """Zamienia słownik `{pole: wartość}` na filtr Qdranta (metadata filtering).

    Równość dla pól tekstowych, a lista wartości → dowolna z nich (`MatchAny`, np. filtr agenta
    po liście plików: `{"source": ["a.md", "b.pdf"]}`).

    TODO(metadata-filtering):
    - zakresy (np. strony, daty) → `models.FieldCondition(key=..., range=models.Range(gte=...))`;
    - flaga `--filter pole=wartość` w `cli.py` (komenda `ask`) przekazywana do `retrieve()`;
    - indeks payloadu dla nowych pól w `store.ensure_collection` (szybsze filtrowanie).
    Jak sprawdzić: `make ask Q="..." ARGS="--filter source=rag_wprowadzenie.md"` – wszystkie
    źródła w odpowiedzi muszą pochodzić z wybranego pliku.
    """
    if not filters:
        return None
    conditions = []
    for key, value in filters.items():
        if isinstance(value, list | tuple | set):
            match: models.Match = models.MatchAny(any=list(value))
        else:
            match = models.MatchValue(value=value)
        conditions.append(models.FieldCondition(key=key, match=match))
    return models.Filter(must=conditions)


def rewrite_query(query: str, settings: Settings) -> str:
    """TODO(query-rewriting): przepisz pytanie użytkownika na lepsze zapytanie do retrievalu.

    Dlaczego: pytania bywają potoczne, wieloczęściowe lub zależne od kontekstu rozmowy
    („a jak to wygląda na studiach II stopnia?”). Embedding takiego pytania słabo trafia.

    Co zrobić (wybierz wariant):
    - rewrite: poproś LLM (`llm.llm_client`, temperature=0) o jedno zwięzłe zapytanie
      w języku dokumentów, bez grzeczności i dygresji;
    - multi-query: wygeneruj 3 warianty, zrób retrieval dla każdego i połącz wyniki (RRF);
    - HyDE: wygeneruj hipotetyczną odpowiedź i zrób embedding JEJ zamiast pytania.
    Jak sprawdzić: `make eval`; zwróć uwagę na pytania wymagające połączenia kilku źródeł.
    """
    raise NotImplementedError("TODO(query-rewriting): zobacz docstring rewrite_query()")
