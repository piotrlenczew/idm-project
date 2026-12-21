"""Reranking: cross-encoder przesortowuje kandydatów z retrievalu.

Bi-encoder (embedding) koduje pytanie i chunk osobno, a cross-encoder czyta je razem, więc ocenia
trafność dokładniej – ale jest wolniejszy, dlatego ocenia tylko `RETRIEVAL_CANDIDATES` kandydatów.

Model działa lokalnie na CPU przez FastEmbed (ONNX Runtime) – Ollama nie ma endpointu do
rerankingu. Przy pierwszym użyciu FastEmbed pobiera model z Hugging Face do `.cache/fastembed/`.
"""

from __future__ import annotations

from dataclasses import replace
from functools import lru_cache
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from fastembed.rerank.cross_encoder import TextCrossEncoder

    from rag.retrieval.retrieve import Hit

CACHE_DIR = ".cache/fastembed"


@lru_cache(maxsize=1)
def cross_encoder(model_name: str) -> TextCrossEncoder:
    """Ładuje cross-encoder raz na proces (import FastEmbed dopiero tutaj – jest ciężki)."""
    from fastembed.rerank.cross_encoder import TextCrossEncoder

    supported = {m["model"] for m in TextCrossEncoder.list_supported_models()}
    if model_name not in supported:
        raise ValueError(
            f"RERANK_MODEL={model_name!r} nie jest obsługiwany przez FastEmbed. "
            f"Wybierz jeden z: {', '.join(sorted(supported))}"
        )
    return TextCrossEncoder(model_name=model_name, cache_dir=CACHE_DIR)


def rerank(query: str, hits: list[Hit], k: int, model_name: str) -> list[Hit]:
    """Zwraca `k` kandydatów o najwyższym wyniku cross-encodera (`Hit.score` = ten wynik)."""
    if not hits:
        return []
    scores = cross_encoder(model_name).rerank(query, [h.text for h in hits])
    rescored = [replace(h, score=float(s)) for h, s in zip(hits, scores, strict=True)]
    return sorted(rescored, key=lambda h: h.score, reverse=True)[:k]
