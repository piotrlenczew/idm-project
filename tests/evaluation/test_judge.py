"""Testy sędziego (LLM-as-a-judge) na atrapie klienta Gemini – bez sieci."""

import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from google.genai import types

from rag.config import load_settings
from rag.evaluation import judge
from rag.evaluation.eval import GoldItem, save_results
from rag.evaluation.judge import Grade, Refusal, judge_answer, judge_results


class FakeModels:
    """Atrapa `client.models`: zapamiętuje wywołania i zwraca zadany werdykt."""

    def __init__(self, verdict: Grade | Refusal) -> None:
        self.verdict = verdict
        self.calls: list[dict[str, Any]] = []

    def generate_content(self, **kwargs: Any) -> SimpleNamespace:
        self.calls.append(kwargs)
        usage = types.GenerateContentResponseUsageMetadata(
            prompt_token_count=300, candidates_token_count=60, thoughts_token_count=20
        )
        return SimpleNamespace(
            parsed=self.verdict, text="", model_version="gemini-test-001", usage_metadata=usage
        )


def fake_client(verdict: Grade | Refusal) -> Any:
    return SimpleNamespace(models=FakeModels(verdict))


SETTINGS = replace(load_settings(env_file=None), judge_api_key="test-key")
IN_SCOPE = GoldItem("q1", "What does ls do?", "Lists files.", ["a.md#Shell"])
OUT_OF_SCOPE = GoldItem("oos", "Who is the president of Peru?", "", [])


def test_in_scope_answer_uses_reference_and_maps_grade() -> None:
    client = fake_client(Grade(reasoning="Covers the only part.", correct=True))
    row = judge_answer(client, SETTINGS, IN_SCOPE, "It lists files.", seed=7)

    call = client.models.calls[0]
    assert call["config"].system_instruction == judge.GRADE_PROMPT
    assert call["config"].response_schema is Grade
    assert call["config"].seed == 7
    assert "Reference answer: Lists files." in call["contents"]
    assert row == {
        "id": "q1",
        "grade": "poprawna",
        "note": "Covers the only part.",
        "model_version": "gemini-test-001",
        "seed": 7,
        "tokens": {"input": 300, "output": 60, "thinking": 20},
    }


def test_incorrect_in_scope_answer_is_bledna() -> None:
    client = fake_client(Grade(reasoning="Contradicts the reference.", correct=False))
    assert (
        judge_answer(client, SETTINGS, IN_SCOPE, "It deletes files.", seed=0)["grade"] == "błędna"
    )


@pytest.mark.parametrize(("refused", "grade"), [(True, "poprawna_odmowa"), (False, "błędna")])
def test_out_of_scope_uses_refusal_prompt_without_reference(refused: bool, grade: str) -> None:
    client = fake_client(Refusal(reasoning="...", refused=refused))
    row = judge_answer(client, SETTINGS, OUT_OF_SCOPE, "The materials do not cover it.", seed=0)

    call = client.models.calls[0]
    assert call["config"].system_instruction == judge.REFUSAL_PROMPT
    assert "Reference answer" not in call["contents"]
    assert row["grade"] == grade


def test_judge_results_skips_graded_and_failed_rows(tmp_path: Path, monkeypatch: Any) -> None:
    golden = tmp_path / "golden.jsonl"
    golden.write_text(
        "".join(
            json.dumps({"id": i, "question": f"{i}?", "answer": "A.", "source_ids": ["a.md#S"]})
            + "\n"
            for i in ("q1", "q2", "q3")
        ),
        encoding="utf-8",
    )
    rows = [
        {"id": "q1", "tags": ["easy"], "answer": "A."},
        {"id": "q2", "tags": ["easy"], "error": "APIError: boom"},  # bez odpowiedzi
        {"id": "q3", "tags": ["easy"], "answer": "A."},
    ]
    results = tmp_path / "run.json"
    results.write_text(json.dumps({"config": {}, "rows": rows}), encoding="utf-8")
    out = tmp_path / "run.judge-seed3.jsonl"
    out.write_text(json.dumps({"id": "q1", "grade": "błędna", "note": ""}) + "\n", encoding="utf-8")
    client = fake_client(Grade(reasoning="ok", correct=True))
    monkeypatch.setattr(judge, "judge_client", lambda _: client)

    path, grades, _ = judge_results(results, golden, SETTINGS, seed=3, report=lambda _: None)

    assert path == out
    assert len(client.models.calls) == 1  # tylko q3: q1 już oceniony, q2 bez odpowiedzi
    assert [json.loads(line)["id"] for line in out.read_text().splitlines()] == ["q1", "q3"]
    assert grades["q1"]["grade"] == "błędna"  # istniejąca ocena nie jest nadpisywana
    assert "q2" not in grades  # błąd generacji – brak odpowiedzi, sędzia jej nie ocenia
    assert "Question: q3?" in client.models.calls[0]["contents"]  # Ocenianym pytaniem jest q3
    assert grades["q3"]["grade"] == "poprawna"  # poprawna ocena dla q3


def test_client_uses_vertex_only_when_project_is_set() -> None:
    assert not judge.judge_client(SETTINGS).vertexai  # Gemini API (AI Studio)
    vertex = replace(SETTINGS, judge_vertex_project="test-project")
    assert judge.judge_client(vertex).vertexai


def test_missing_api_key_is_a_readable_error() -> None:
    with pytest.raises(RuntimeError, match="JUDGE_API_KEY"):
        judge.judge_client(replace(SETTINGS, judge_api_key=""))


def test_saved_config_masks_judge_key(tmp_path: Path) -> None:
    results = {"rows": [], "summary": {"questions": 0}, "by_tag": {}}
    path = save_results(results, SETTINGS, tmp_path, "test")
    assert json.loads(path.read_text())["config"]["judge_api_key"] == "***"
