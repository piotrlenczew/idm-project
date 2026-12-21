import pytest

from rag.evaluation.eval import progress_line, recall_at_k, reciprocal_rank


def test_recall_at_k():
    retrieved = [["a"], ["b", "c"], ["d"]]
    assert recall_at_k(retrieved, ["a", "d"], k=1) == 0.5
    assert recall_at_k(retrieved, ["a", "d"], k=3) == 1.0
    assert recall_at_k(retrieved, ["c"], k=2) == 1.0


def test_reciprocal_rank():
    retrieved = [["x"], ["y"], ["a"]]
    assert reciprocal_rank(retrieved, ["a"]) == pytest.approx(1 / 3)
    assert reciprocal_rank(retrieved, ["zzz"]) == 0.0
    assert reciprocal_rank(retrieved, ["y", "a"]) == 0.5


def test_progress_line():
    row = {"id": "q1", "latency_s": 12.34, "tool_calls": 2}
    assert progress_line(row, 1, 3, 60.0) == "[1/3] q1: 12.3 s, narzędzia: 2 · zostało ok. 2 min"
    assert progress_line({"id": "q3", "error": "500"}, 3, 3, 90.0) == "[3/3] q3: błąd 500"
