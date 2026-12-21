import pytest

from rag.config import load_settings


def test_defaults(monkeypatch):
    for var in ("LLM_MODEL", "EMBED_BASE_URL", "LLM_BASE_URL", "STRUCTURED_OUTPUT"):
        monkeypatch.delenv(var, raising=False)
    s = load_settings(env_file=None)
    assert s.llm_model == "qwen3.5:4b"
    assert s.embed_base_url == s.llm_base_url  # embeddingi domyślnie z tego samego serwera
    assert s.is_local_ollama


def test_invalid_structured_mode(monkeypatch):
    monkeypatch.setenv("STRUCTURED_OUTPUT", "magic")
    with pytest.raises(ValueError, match="STRUCTURED_OUTPUT"):
        load_settings(env_file=None)


def test_invalid_retrieval_mode(monkeypatch):
    monkeypatch.setenv("RETRIEVAL", "sparse")
    with pytest.raises(ValueError, match="RETRIEVAL"):
        load_settings(env_file=None)


def test_agent_fragment_limit_must_fit_start_context(monkeypatch):
    monkeypatch.setenv("TOP_K", "4")
    monkeypatch.setenv("AGENT_MAX_FRAGMENTS", "3")
    with pytest.raises(ValueError, match="AGENT_MAX_FRAGMENTS"):
        load_settings(env_file=None)


def test_invalid_agent_mode(monkeypatch):
    monkeypatch.setenv("AGENT_MODE", "manual")
    with pytest.raises(ValueError, match="AGENT_MODE"):
        load_settings(env_file=None)
