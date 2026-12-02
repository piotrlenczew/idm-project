"""Pliki ocen odpowiedzi – wspólne dla oceny ręcznej (`scripts/grade_answers.py`) i sędziego
(`judge.py`).

Plik ocen leży obok pliku wyników (`<wyniki>.grades.jsonl`, `<wyniki>.judge-seed<N>.jsonl`),
jedna linia na pytanie: `{"id", "grade", "note", ...}`, w kolejności pytań z wyników.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

GRADES = ("poprawna", "błędna", "poprawna_odmowa")


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    """Wiersze pliku JSONL (puste linie pomijane; brak pliku = pusta lista)."""
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def write_grades(path: Path, grades: dict[str, dict[str, Any]], rows: list[dict[str, Any]]) -> None:
    """Zapisuje oceny w kolejności pytań z wyników (a nie oceniania), żeby plik był czytelny."""
    ordered = [grades[r["id"]] for r in rows if r["id"] in grades]
    path.write_text(
        "".join(json.dumps(g, ensure_ascii=False) + "\n" for g in ordered), encoding="utf-8"
    )


def grade_summary(grades: dict[str, dict[str, Any]], rows: list[dict[str, Any]]) -> list[str]:
    """Zestawienie ocen (ręcznych albo sędziego): wszystkie pytania i osobno każdy tag."""
    tags = sorted({tag for row in rows for tag in row["tags"]})
    groups = [("wszystkie", rows), *((t, [r for r in rows if t in r["tags"]]) for t in tags)]
    lines = []
    for name, group in groups:
        counts = Counter(grades[r["id"]]["grade"] for r in group if r["id"] in grades)
        graded = sum(counts.values())
        parts = [f"{g} {counts[g]} ({counts[g] / graded:.0%})" for g in GRADES if graded]
        lines.append(f"{name}: ocenione {graded}/{len(group)}" + "".join(f" · {p}" for p in parts))
    return lines
