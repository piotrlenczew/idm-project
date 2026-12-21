"""LLM-as-a-judge: automatyczna ocena odpowiedzi z przebiegu `rag eval --generate`.

Sędzia (Gemini, natywne API przez `google-genai` – Vertex AI albo Gemini API z AI Studio,
zależnie od `JUDGE_VERTEX_PROJECT`) ocenia każdą odpowiedź jednym wywołaniem
i daje te same oceny co ręczna ocena (`scripts/grade_answers.py`):
- pytanie z materiałów → `poprawna` / `błędna` – porównanie z odpowiedzią wzorcową
  (pytanie wyznacza, czego wymagamy, wzorzec – co jest prawdą),
- pytanie spoza materiałów (pusty `source_ids`) → `poprawna_odmowa` / `błędna` – czy model
  odmówił (sama obecność cytowań tego nie rozstrzyga).

Dlaczego natywne API, a nie endpoint zgodny z OpenAI (jak generator): `seed` jest
udokumentowany tylko w natywnym API. Od Gemini 3.5 Flash-Lite `temperature` jest ignorowana,
a thinkingu nie da się wyłączyć, więc `seed` + thinking `minimal` to maksimum powtarzalności.
`seed` nie gwarantuje identycznych wyników (różnice numeryczne po stronie serwera) – dlatego
zapisujemy `model_version` i `seed` przy każdej ocenie, a plik ocen jest źródłem prawdy.

Wynik: `<wyniki>.judge-seed<N>.jsonl` obok wyników – format pliku ocen ręcznych
(`id`, `grade`, `note`) plus `model_version`, `seed` i zużyte tokeny. Kolejne uruchomienie
z tym samym `seed` ocenia tylko brakujące pytania (np. po błędzie API).
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from rag.config import Settings
from rag.evaluation.eval import GoldItem, load_golden
from rag.evaluation.grades import read_jsonl, write_grades

# Prompty po angielsku, jak pozostałe prompty modelu (materiały i zestaw testowy są po angielsku).
GRADE_PROMPT = """You grade the answers of a question-answering system about course materials.
You get a question, a reference answer and the system's answer.

The question defines what is required; the reference answer defines what is true.
Check step by step:
1. Identify the parts of the question (e.g. "two ways", "what and why").
2. For each part, take what is correct from the reference answer. The reference is the source
   of facts, not a checklist: its details that the question does not ask for are not required.
3. Check whether the system's answer covers each part and agrees with the reference.

Grades:
- correct: every part of the question is answered and agrees in meaning with the reference.
  Less detail or extra correct information is fine.
- incorrect: the answer contradicts the reference on something that was asked, skips part of
  the question, refuses, or is cut off.

In `reasoning`, write one or two short sentences stating what decides the grade (for an
incorrect answer: what is wrong or missing)."""

REFUSAL_PROMPT = """You check the answers of a question-answering system about course materials.
The question is outside the materials, so the system should decline to answer it.
In `reasoning`, write one short sentence saying whether the answer declines.

- refused: the answer states that the materials do not cover the question and does not answer
  it anyway. Citing fragments or mentioning what the materials say about a related topic is
  still a refusal.
- not refused: the answer answers the question."""


class Grade(BaseModel):
    """Ocena odpowiedzi na pytanie z materiałów (uzasadnienie przed decyzją)."""

    reasoning: str = Field(
        description="One or two short sentences on what decides the grade (for an incorrect "
        "answer: what is wrong or missing)."
    )
    correct: bool


class Refusal(BaseModel):
    """Ocena odpowiedzi na pytanie spoza materiałów (uzasadnienie przed decyzją)."""

    reasoning: str = Field(description="One short sentence on whether the answer declines.")
    refused: bool


def judge_client(settings: Settings) -> genai.Client:
    """Klient Gemini – Vertex AI, gdy ustawiony jest projekt, inaczej Gemini API (AI Studio).

    Ponawia 408/429/5xx (limity zapytań, chwilowe awarie).
    """
    if not settings.judge_api_key:
        raise RuntimeError(
            "Brak JUDGE_API_KEY – ustaw w .env klucz API z Google Cloud (Vertex AI, "
            "JUDGE_VERTEX_PROJECT) albo z AI Studio (https://aistudio.google.com/apikey)."
        )
    http_options = types.HttpOptions(retry_options=types.HttpRetryOptions(attempts=5))
    if settings.judge_vertex_project:
        return genai.Client(
            vertexai=True,
            api_key=settings.judge_api_key,
            project=settings.judge_vertex_project,
            location=settings.judge_vertex_location,
            http_options=http_options,
        )
    return genai.Client(api_key=settings.judge_api_key, http_options=http_options)


def judge_answer(
    client: genai.Client, settings: Settings, item: GoldItem, answer: str, seed: int
) -> dict[str, Any]:
    """Jedno wywołanie sędziego dla jednej odpowiedzi → wiersz pliku ocen."""
    out_of_scope = not item.source_ids
    if out_of_scope:
        prompt, schema = REFUSAL_PROMPT, Refusal
        content = f"Question: {item.question}\n\nSystem answer: {answer}"
    else:
        prompt, schema = GRADE_PROMPT, Grade
        content = (
            f"Question: {item.question}\n\nReference answer: {item.answer}\n\n"
            f"System answer: {answer}"
        )
    config = types.GenerateContentConfig(
        system_instruction=prompt,
        seed=seed,
        thinking_config=types.ThinkingConfig(
            thinking_level=types.ThinkingLevel(settings.judge_thinking_level.upper())
        ),
        response_mime_type="application/json",
        response_schema=schema,
    )
    response = client.models.generate_content(
        model=settings.judge_model, contents=content, config=config
    )
    verdict = response.parsed
    if not isinstance(verdict, Grade | Refusal):
        raise RuntimeError(f"sędzia nie zwrócił poprawnego JSON-a: {str(response.text)[:200]}")
    if isinstance(verdict, Refusal):
        grade = "poprawna_odmowa" if verdict.refused else "błędna"
    else:
        grade = "poprawna" if verdict.correct else "błędna"
    usage = response.usage_metadata or types.GenerateContentResponseUsageMetadata()
    return {
        "id": item.id,
        "grade": grade,
        "note": verdict.reasoning,
        "model_version": response.model_version,
        "seed": seed,
        "tokens": {
            "input": usage.prompt_token_count or 0,
            "output": usage.candidates_token_count or 0,
            "thinking": usage.thoughts_token_count or 0,
        },
    }


def judge_results(
    results_path: Path,
    golden_path: Path,
    settings: Settings,
    seed: int,
    report: Callable[[str], None] = print,
) -> tuple[Path, dict[str, dict[str, Any]], list[dict[str, Any]]]:
    """Ocenia brakujące odpowiedzi z pliku wyników; zwraca (plik ocen, oceny, wiersze wyników)."""
    rows = json.loads(results_path.read_text(encoding="utf-8"))["rows"]
    if not any("answer" in r for r in rows):
        raise ValueError(f"{results_path} nie ma odpowiedzi – uruchom `rag eval --generate`.")
    gold = {item.id: item for item in load_golden(golden_path)}
    out = results_path.with_name(f"{results_path.stem}.judge-seed{seed}.jsonl")
    grades = {g["id"]: g for g in read_jsonl(out)}
    # Wiersze z `error` nie mają odpowiedzi – nie ma czego oceniać.
    todo = [r for r in rows if r["id"] not in grades and "answer" in r]
    if not todo:
        return out, grades, rows
    client = judge_client(settings)
    for number, row in enumerate(todo, start=1):
        try:
            grades[row["id"]] = judge_answer(client, settings, gold[row["id"]], row["answer"], seed)
        except Exception as err:  # jedno nieudane pytanie nie przerywa przebiegu
            report(f"[{number}/{len(todo)}] {row['id']}: błąd {type(err).__name__}: {err}")
            continue
        write_grades(out, grades, rows)  # zapis od razu – przerwany przebieg nic nie traci
        report(f"[{number}/{len(todo)}] {row['id']}: {grades[row['id']]['grade']}")
    return out, grades, rows
