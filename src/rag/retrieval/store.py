"""Vector store: Qdrant (serwer z docker-compose albo tryb lokalny bez Dockera).

`QDRANT_URL` może mieć postać:
- `http://localhost:6333` – serwer Qdrant (docker compose up),
- `local:./.qdrant`       – tryb embedded: dane w katalogu, bez Dockera (wolniejszy, jeden proces),
- `:memory:`              – w pamięci (testy).
"""

from __future__ import annotations

import atexit

from qdrant_client import QdrantClient, models

from rag.indexing.chunking import Chunk

DENSE = "dense"  # wektor z modelu embeddingów
BM25 = "bm25"  # wektor sparse BM25 (rag.retrieval.bm25); IDF dolicza Qdrant


_clients: dict[str, QdrantClient] = {}


def get_client(url: str) -> QdrantClient:
    """Klient Qdranta dla `QDRANT_URL` (jeden na proces – tryb lokalny blokuje katalog z danymi)."""
    if url not in _clients:
        if url == ":memory:":
            _clients[url] = QdrantClient(location=":memory:")
        elif url.startswith("local:"):
            _clients[url] = QdrantClient(path=url.removeprefix("local:"))
        else:
            _clients[url] = QdrantClient(url=url, timeout=10)
    return _clients[url]


@atexit.register
def close_clients() -> None:
    """Zamyka klientów przy wyjściu (tryb lokalny zapisuje wtedy dane i zwalnia blokadę)."""
    for client in _clients.values():
        client.close()
    _clients.clear()


def ensure_collection(client: QdrantClient, name: str, dim: int, recreate: bool = False) -> None:
    """Tworzy kolekcję: wektor dense (cosinus) i sparse BM25 (z IDF liczonym przez Qdranta).

    Przy niezgodnym wymiarze albo braku wektora BM25 (kolekcja sprzed E2) rzuca czytelny błąd.
    """
    if recreate and client.collection_exists(name):
        client.delete_collection(name)
    if client.collection_exists(name):
        params = client.get_collection(name).config.params
        existing = params.vectors
        size = existing[DENSE].size if isinstance(existing, dict) else None
        if size != dim:
            raise RuntimeError(
                f"Kolekcja {name!r} ma wektory o wymiarze {size}, a model embeddingów zwraca {dim}. "
                "Zmieniono EMBED_MODEL? Uruchom ingest z --recreate."
            )
        if not has_bm25(client, name):
            raise RuntimeError(
                f"Kolekcja {name!r} nie ma wektora sparse {BM25!r} (utworzona przed dodaniem BM25). "
                "Uruchom: make ingest ARGS=--recreate"
            )
        return
    client.create_collection(
        collection_name=name,
        vectors_config={DENSE: models.VectorParams(size=dim, distance=models.Distance.COSINE)},
        sparse_vectors_config={BM25: models.SparseVectorParams(modifier=models.Modifier.IDF)},
    )
    # Indeksy payloadu przyspieszają filtrowanie po metadanych (metadata filtering).
    # Tryb lokalny ich nie obsługuje (filtruje bez indeksu), więc tam je pomijamy.
    if client.init_options.get("path") or client.init_options.get("location") == ":memory:":
        return
    for field_name in ("source", "chunking"):
        client.create_payload_index(name, field_name, models.PayloadSchemaType.KEYWORD)


def has_bm25(client: QdrantClient, collection: str) -> bool:
    """Czy kolekcja ma wektor sparse BM25 (kolekcje sprzed E2 go nie mają)."""
    sparse = client.get_collection(collection).config.params.sparse_vectors or {}
    return BM25 in sparse


def upsert_chunks(
    client: QdrantClient,
    collection: str,
    chunks: list[Chunk],
    vectors: list[list[float]],
    embed_model: str,
    sparse_vectors: list[models.SparseVector],
) -> None:
    """Zapisuje chunki z wektorami dense i BM25; tekst i metadane lądują w payloadzie."""
    points = [
        models.PointStruct(
            id=chunk.id,
            vector={DENSE: vector, BM25: sparse},
            payload={"text": chunk.text, "embed_model": embed_model, **chunk.metadata},
        )
        for chunk, vector, sparse in zip(chunks, vectors, sparse_vectors, strict=True)
    ]
    for i in range(0, len(points), 256):
        client.upsert(collection_name=collection, points=points[i : i + 256])


def get_chunk(
    client: QdrantClient, collection: str, source: str, chunk_index: int, chunking: str | None
) -> models.Record | None:
    """Chunk o numerze `chunk_index` w pliku `source` albo None, gdy takiego nie ma.

    `chunking` zawęża wynik do jednej strategii, gdy kolekcja ma ich kilka (None = bez filtra).
    """
    fields = {"source": source, "chunk_index": chunk_index, "chunking": chunking}
    conditions = [
        models.FieldCondition(key=key, match=models.MatchValue(value=value))
        for key, value in fields.items()
        if value is not None
    ]
    points, _ = client.scroll(
        collection_name=collection,
        scroll_filter=models.Filter(must=conditions),
        limit=1,
        with_payload=True,
    )
    return points[0] if points else None


def search(
    client: QdrantClient,
    collection: str,
    vector: list[float] | models.SparseVector,
    k: int,
    query_filter: models.Filter | None = None,
    using: str = DENSE,
) -> list[models.ScoredPoint]:
    """Najbliższe punkty dla wektora dense (`using=DENSE`) albo sparse BM25 (`using=BM25`)."""
    if not client.collection_exists(collection):
        raise RuntimeError(f"Kolekcja {collection!r} nie istnieje. Uruchom najpierw: make ingest")
    if using == BM25 and not has_bm25(client, collection):
        raise RuntimeError(
            f"Kolekcja {collection!r} nie ma wektora sparse {BM25!r}, potrzebnego przy "
            "RETRIEVAL=bm25/hybrid. Uruchom: make ingest ARGS=--recreate"
        )
    response = client.query_points(
        collection_name=collection,
        query=vector,
        using=using,
        limit=k,
        query_filter=query_filter,
        with_payload=True,
    )
    return response.points
