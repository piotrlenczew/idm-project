"""BM25 jako wektory sparse w Qdrancie (wyszukiwanie leksykalne, bag of words).

Qdrant liczy wynik wektorów sparse jako sumę iloczynów wartości o wspólnych indeksach, a przy
`Modifier.IDF` mnoży każdy składnik przez IDF termu policzone na całej kolekcji. Wystarczy więc
zapisać w dokumencie część wzoru BM25 zależną od liczby wystąpień (tf) i długości chunka,
a w zapytaniu wartość 1 dla każdego termu:

    score(q, d) = Σ_{t ∈ q ∩ d} IDF(t) · tf · (k1 + 1) / (tf + k1 · (1 − b + b · |d| / avgdl))

Tokenizacja jest celowo prosta: małe litery, ciągi liter, cyfr i `_` (`git stash` → `git`,
`stash`; `-fsanitize=thread` → `fsanitize`, `thread`). Bez stemmingu i stop words – częste słowa
i tak dostają niskie IDF. Indeks termu to crc32 tokenu – stały między procesami (w przeciwieństwie
do `hash()`), więc ingest i zapytania liczą te same indeksy.
"""

from __future__ import annotations

import re
import zlib
from collections import Counter

from qdrant_client import models

TOKEN_RE = re.compile(r"[a-z0-9_]+")
K1 = 1.2
B = 0.75


def tokenize(text: str) -> list[str]:
    """Tokeny BM25: małe litery, ciągi liter, cyfr i podkreśleń."""
    return TOKEN_RE.findall(text.lower())


def term_index(token: str) -> int:
    """Indeks termu w wektorze sparse (crc32 – deterministyczny, mieści się w u32 Qdranta)."""
    return zlib.crc32(token.encode("utf-8"))


def _counts(text: str) -> Counter[int]:
    return Counter(term_index(t) for t in tokenize(text))


def average_length(texts: list[str]) -> float:
    """Średnia liczba tokenów w dokumencie (avgdl we wzorze BM25); co najmniej 1."""
    if not texts:
        return 1.0
    return max(1.0, sum(len(tokenize(t)) for t in texts) / len(texts))


def document_vector(text: str, avg_len: float) -> models.SparseVector:
    """Wektor sparse chunka: część BM25 zależna od tf i długości (IDF dolicza Qdrant)."""
    counts = _counts(text)
    length = sum(counts.values())
    norm = K1 * (1 - B + B * length / avg_len)
    indices = sorted(counts)
    values = [counts[i] * (K1 + 1) / (counts[i] + norm) for i in indices]
    return models.SparseVector(indices=indices, values=values)


def query_vector(query: str) -> models.SparseVector:
    """Wektor sparse zapytania: 1 dla każdego termu (powtórzenia w pytaniu nie zwiększają wagi)."""
    indices = sorted(set(_counts(query)))
    return models.SparseVector(indices=indices, values=[1.0] * len(indices))
