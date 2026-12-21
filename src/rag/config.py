"""Konfiguracja projektu wczytywana z pliku `.env` i zmiennych środowiskowych.

Cała konfiguracja jest w jednym miejscu, żeby było jasne, co można zmienić bez dotykania kodu.
Przełączenie z lokalnej Ollamy na Gemini API to wyłącznie zmiana `.env`
(obie usługi mają API zgodne z OpenAI).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from urllib.parse import urlparse

from dotenv import load_dotenv

STRUCTURED_OUTPUT_MODES = ("auto", "native", "tool", "prompt")
CHUNKING_STRATEGIES = ("fixed", "recursive")
RETRIEVAL_MODES = ("dense", "bm25", "hybrid")
# assisted – agent startuje od retrievalu RAG i dobiera braki; autonomous – sam szuka od zera.
AGENT_MODES = ("assisted", "autonomous")
JUDGE_THINKING_LEVELS = ("minimal", "low", "medium", "high")


def _env(name: str, default: str) -> str:
    """Zwraca zmienną środowiskową albo wartość domyślną (pusty string traktujemy jak brak)."""
    value = os.getenv(name)
    return value if value not in (None, "") else default


@dataclass(frozen=True)
class Settings:
    """Wszystkie ustawienia projektu. Nazwy pól odpowiadają zmiennym w `.env`."""

    # --- LLM (chat completions) ---
    llm_base_url: str
    llm_api_key: str
    llm_model: str
    # "none" wyłącza tryb thinking w qwen3.5 (w Ollamie: ~100x krótszy czas odpowiedzi).
    # Pusty string = nie wysyłaj parametru (np. gdy provider go nie obsługuje).
    llm_reasoning_effort: str
    llm_temperature: float

    # --- Embedding ---
    embed_base_url: str
    embed_api_key: str
    embed_model: str
    # Instrukcja doklejana do zapytań (nie do dokumentów) – qwen3-embedding jest trenowany
    # asymetrycznie. Pusty string = brak instrukcji (np. dla modeli Gemini).
    embed_query_instruction: str

    # --- Dane ---
    data_dir: str
    # Naprawa zepsutych ligatur w PDF-ach („operaAons” → „operations”, `normalize.fix_ligatures`).
    fix_pdf_ligatures: bool

    # --- Vector store ---
    qdrant_url: str
    collection: str

    # --- RAG ---
    top_k: int
    # dense (embeddingi) | bm25 (leksykalnie) | hybrid (oba, fuzja RRF) – patrz `rag.retrieval.retrieve`.
    retrieval: str
    # Ilu kandydatów pobiera każda metoda przed fuzją (hybrid) i rerankingiem.
    retrieval_candidates: int
    # Cross-encoder z FastEmbed do rerankingu kandydatów; pusty = bez rerankingu.
    rerank_model: str
    chunking: str
    chunk_size: int
    chunk_overlap: int
    structured_output: str

    # --- Agent (`rag agent`, `rag eval --agent`) ---
    # Wywołania modelu z narzędziami po startowym retrievalu (każde może zwrócić kilka tool_calls).
    agent_max_rounds: int
    # assisted | autonomous (patrz `AGENT_MODES` i `rag.agent`).
    agent_mode: str
    # Rundy pętli w trybie autonomous (bez startowego retrievalu potrzeba ich więcej).
    agent_autonomous_max_rounds: int
    # Różnych fragmentów na pytanie (startowe TOP_K + dobrane narzędziami) – chroni okno kontekstu.
    agent_max_fragments: int
    # Fragmentów na dodatkowe search_docs (najlepsze dla całego pytania są już w startowych TOP_K).
    agent_search_k: int
    # Limit tokenów odpowiedzi w pętli – wywołanie narzędzia to kilkadziesiąt tokenów; limit ucina
    # szkice odpowiedzi pisane zamiast „DONE” (odpowiedź końcowa powstaje osobno, bez limitu).
    agent_loop_max_tokens: int

    # --- LLM-as-a-judge (ocena odpowiedzi, `rag judge`; natywne API Gemini) ---
    judge_api_key: str
    judge_model: str
    # Gemini 3+ nie pozwala wyłączyć thinkingu – "minimal" to najniższy poziom.
    judge_thinking_level: str
    # Ustala losowanie, ale nie gwarantuje identycznych wyników (różnice numeryczne na serwerze).
    judge_seed: int
    # Pusty = Gemini API (AI Studio); ID projektu Google Cloud = Vertex AI (rozliczenie przez
    # konto rozliczeniowe projektu, np. środki z przedmiotu). Klucz to wtedy klucz API z Cloud.
    judge_vertex_project: str
    judge_vertex_location: str

    def validate(self) -> None:
        """Sprawdza wartości, które łatwo wpisać błędnie, i rzuca czytelny błąd."""
        if self.structured_output not in STRUCTURED_OUTPUT_MODES:
            raise ValueError(
                f"STRUCTURED_OUTPUT={self.structured_output!r}; dozwolone: {STRUCTURED_OUTPUT_MODES}"
            )
        if self.chunking not in CHUNKING_STRATEGIES:
            raise ValueError(f"CHUNKING={self.chunking!r}; dozwolone: {CHUNKING_STRATEGIES}")
        if self.judge_thinking_level not in JUDGE_THINKING_LEVELS:
            raise ValueError(
                f"JUDGE_THINKING_LEVEL={self.judge_thinking_level!r}; "
                f"dozwolone: {JUDGE_THINKING_LEVELS}"
            )
        if self.retrieval not in RETRIEVAL_MODES:
            raise ValueError(f"RETRIEVAL={self.retrieval!r}; dozwolone: {RETRIEVAL_MODES}")
        if self.retrieval_candidates < 1:
            raise ValueError("RETRIEVAL_CANDIDATES musi być dodatnie (np. 20)")
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("CHUNK_OVERLAP musi być mniejszy niż CHUNK_SIZE")
        if self.agent_mode not in AGENT_MODES:
            raise ValueError(f"AGENT_MODE={self.agent_mode!r}; dozwolone: {AGENT_MODES}")
        for name in (
            "agent_max_rounds",
            "agent_autonomous_max_rounds",
            "agent_search_k",
            "agent_loop_max_tokens",
        ):
            if getattr(self, name) < 1:
                raise ValueError(f"{name.upper()} musi być dodatnie")
        if self.agent_max_fragments < self.top_k:
            # Inaczej agent ucinałby startowe fragmenty i nie startowałby od kontekstu RAG.
            raise ValueError("AGENT_MAX_FRAGMENTS musi być ≥ TOP_K")

    @property
    def is_local_ollama(self) -> bool:
        """Czy LLM działa lokalnie (wtedy `make check` sprawdza też Ollamę i pobrane modele)."""
        host = urlparse(self.llm_base_url).hostname
        return host in ("localhost", "127.0.0.1")


def load_settings(env_file: str | None = ".env") -> Settings:
    """Wczytuje `.env` (jeśli istnieje) i buduje obiekt `Settings`.

    Zmienne ustawione w powłoce mają pierwszeństwo przed `.env`
    (np. `LLM_MODEL=qwen3.5:9b make ask Q="..."`).
    """
    if env_file:
        load_dotenv(env_file, override=False)

    llm_base_url = _env("LLM_BASE_URL", "http://localhost:11434/v1")
    llm_api_key = _env("LLM_API_KEY", "ollama")
    settings = Settings(
        llm_base_url=llm_base_url,
        llm_api_key=llm_api_key,
        llm_model=_env("LLM_MODEL", "qwen3.5:4b"),
        llm_reasoning_effort=os.getenv("LLM_REASONING_EFFORT", "none"),
        llm_temperature=float(_env("LLM_TEMPERATURE", "0")),
        embed_base_url=_env("EMBED_BASE_URL", llm_base_url),
        embed_api_key=_env("EMBED_API_KEY", llm_api_key),
        embed_model=_env("EMBED_MODEL", "qwen3-embedding:0.6b"),
        embed_query_instruction=os.getenv(
            "EMBED_QUERY_INSTRUCTION",
            "Given a question, retrieve passages from the documents that answer it",
        ),
        data_dir=_env("DATA_DIR", "data/raw"),
        fix_pdf_ligatures=_env("FIX_PDF_LIGATURES", "true").lower() in ("1", "true", "yes"),
        qdrant_url=_env("QDRANT_URL", "http://localhost:6333"),
        collection=_env("COLLECTION", "docs"),
        top_k=int(_env("TOP_K", "4")),
        retrieval=_env("RETRIEVAL", "hybrid"),
        retrieval_candidates=int(_env("RETRIEVAL_CANDIDATES", "20")),
        rerank_model=os.getenv("RERANK_MODEL", "BAAI/bge-reranker-v2-m3-int8"),
        chunking=_env("CHUNKING", "recursive"),
        chunk_size=int(_env("CHUNK_SIZE", "600")),
        chunk_overlap=int(_env("CHUNK_OVERLAP", "100")),
        structured_output=_env("STRUCTURED_OUTPUT", "auto"),
        agent_max_rounds=int(_env("AGENT_MAX_ROUNDS", "2")),
        agent_mode=_env("AGENT_MODE", "assisted"),
        agent_autonomous_max_rounds=int(_env("AGENT_AUTONOMOUS_MAX_ROUNDS", "4")),
        agent_max_fragments=int(_env("AGENT_MAX_FRAGMENTS", "10")),
        agent_search_k=int(_env("AGENT_SEARCH_K", "3")),
        agent_loop_max_tokens=int(_env("AGENT_LOOP_MAX_TOKENS", "128")),
        judge_api_key=_env("JUDGE_API_KEY", ""),
        judge_model=_env("JUDGE_MODEL", "gemini-3.5-flash-lite"),
        judge_thinking_level=_env("JUDGE_THINKING_LEVEL", "minimal"),
        judge_seed=int(_env("JUDGE_SEED", "0")),
        judge_vertex_project=_env("JUDGE_VERTEX_PROJECT", ""),
        judge_vertex_location=_env("JUDGE_VERTEX_LOCATION", "global"),
    )
    settings.validate()
    return settings


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Ustawienia wczytane raz na proces (wygodne w CLI)."""
    return load_settings()
