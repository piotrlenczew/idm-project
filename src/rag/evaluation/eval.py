"""Ewaluacja retrievalu (i opcjonalnie generacji) na złotym zbiorze.

Format złotego zbioru (JSONL, jeden obiekt na linię):
    {"id": "q1", "question": "...", "answer": "...", "source_ids": ["plik.md#Sekcja"],
     "tags": ["easy"], "needs_review": false}

`source_ids` to identyfikatory źródeł niezależne od chunkingu (patrz `ingest.source_ids_for`).
Pusta lista oznacza pytanie spoza dokumentów – oczekujemy, że model odmówi odpowiedzi.

Metryki retrievalu (liczone tylko dla pytań z niepustym `source_ids`):
- recall@k: jaka część oczekiwanych źródeł pojawiła się w top-k chunkach,
- MRR (Mean Reciprocal Rank): średnia z 1/pozycja pierwszego trafnego chunka (0, gdy brak).
- ctx_chars: ile znaków kontekstu trafia do modelu (top-k chunków) – przy porównywaniu
  strategii chunkingu recall@k ma sens tylko obok tego budżetu (większe chunki = wyższy recall).
- retrieve_s: czas retrievalu (z fuzją i rerankingiem, jeśli włączone).

Metryki generacji (`--generate`):
- refusal_ok: model odpowiedział na pytanie z dokumentów / odmówił na pytanie spoza nich,
- citation_hit: wśród cytowanych chunków jest oczekiwane źródło,
- inline_cited: odpowiedź ma w tekście znaczniki [n] przy twierdzeniach,
- latency_s: czas retrieval + generacja.

Agent (`--agent`, `rag.agent`): metryki retrievalu dotyczą startowego retrievalu pytaniem (tego
samego co w RAG), a odpowiedź i cytowania – wszystkich fragmentów zebranych przez agenta:
- tool_calls: liczba wywołań narzędzi przez model (bez startowego retrievalu),
- fragments: liczba fragmentów w kontekście odpowiedzi końcowej,
- context_recall: jaka część oczekiwanych źródeł jest wśród fragmentów zebranych przez agenta
  (recall „na zobaczonych fragmentach”; w trybie `AGENT_MODE=autonomous` to jedyny recall
  agenta – recall@k i MRR w wierszu dotyczą wtedy retrievalu RAG, którego agent nie widział).
Wiersz ma też `context` (fragmenty, które widział model przy odpowiedzi, w kolejności numerów)
i `agent_steps` (ślad wywołań narzędzi).
"""

from __future__ import annotations

import json
import statistics
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from rag.config import Settings
from rag.generation.generate import answer_question
from rag.retrieval.retrieve import Hit, retrieve


@dataclass
class GoldItem:
    id: str
    question: str
    answer: str
    source_ids: list[str]
    tags: list[str] = field(default_factory=list)
    needs_review: bool = False


def load_golden(path: Path) -> list[GoldItem]:
    """Wczytuje złoty zbiór z pliku JSONL (puste linie są pomijane)."""
    items = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            items.append(GoldItem(**json.loads(line)))
    return items


# --------------------------------------------------------------------------- metryki


def recall_at_k(retrieved: list[list[str]], relevant: list[str], k: int) -> float:
    """Ułamek oczekiwanych źródeł obecnych w top-k (każdy chunk może mieć kilka source_ids)."""
    found = {sid for ids in retrieved[:k] for sid in ids}
    return len(found & set(relevant)) / len(relevant)


def reciprocal_rank(retrieved: list[list[str]], relevant: list[str]) -> float:
    """1 / pozycja pierwszego chunka zawierającego którekolwiek oczekiwane źródło."""
    for rank, ids in enumerate(retrieved, start=1):
        if set(ids) & set(relevant):
            return 1.0 / rank
    return 0.0


# --------------------------------------------------------------------------- przebieg


def evaluate(
    items: list[GoldItem],
    settings: Settings,
    ks: tuple[int, ...] = (1, 3, 5),
    generate: bool = False,
    collection: str | None = None,
    agent: bool = False,
    report: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    """Liczy metryki dla całego złotego zbioru. Zwraca słownik z wynikami per pytanie i średnimi.

    `agent=True` – odpowiedzi z agenta (`rag.agent.run_agent`) zamiast zwykłego RAG.
    `report` dostaje po każdym pytaniu linię postępu (np. `print`); None = bez postępu.
    """
    if agent:
        from rag.agent import run_agent

    max_k = max(ks)
    rows: list[dict[str, Any]] = []
    started = time.perf_counter()
    for number, item in enumerate(items, start=1):
        row: dict[str, Any] = {"id": item.id, "question": item.question, "tags": item.tags}
        t0 = time.perf_counter()
        hits: list[Hit] = retrieve(item.question, settings, k=max_k, collection=collection)
        row["retrieve_s"] = round(time.perf_counter() - t0, 3)
        # Pobrane chunki – do analizy błędów bez ponownego retrievalu; model widział pierwsze
        # TOP_K z nich (cytowanie [n] = retrieved[n - 1]). Zamiast tekstu zapisujemy położenie
        # chunka w bloku (`start`, `length`) – tekst odtwarza się z korpusu.
        row["retrieved"] = [chunk_position(h) for h in hits]
        result = None
        if generate or agent:
            try:
                if agent:
                    result = run_agent(item.question, settings, collection=collection)
                else:
                    result = answer_question(
                        item.question, settings, k=settings.top_k, collection=collection
                    )
            except Exception as err:  # jedno nieudane pytanie nie przerywa całego przebiegu
                row["error"] = f"{type(err).__name__}: {err}"
        if result is not None:
            cited = {sid for h in result.cited_hits() for sid in h.source_ids}
            row |= {
                "answer": result.answer.answer,
                "citations": result.cited_numbers,
                "latency_s": result.retrieve_s + result.generate_s,
                "structured_mode": result.mode,
                # Odmowa poprawna, gdy pytanie jest spoza dokumentów (pusty source_ids).
                "refusal_ok": result.answered_from_context == bool(item.source_ids),
                "citation_hit": bool(cited & set(item.source_ids)) if item.source_ids else None,
                # Czy odpowiedź ma znaczniki [n] w tekście (tylko dla pytań z odpowiedzią).
                "inline_cited": result.has_inline_citations if item.source_ids else None,
            }
            if agent:
                row |= {
                    "tool_calls": len(result.tool_calls),
                    "fragments": len(result.hits),
                    "context_recall": (
                        recall_at_k(
                            [h.source_ids for h in result.hits], item.source_ids, len(result.hits)
                        )
                        if item.source_ids
                        else None
                    ),
                    "context": [chunk_position(h) for h in result.hits],
                    "agent_steps": [
                        {"kind": s.kind, "arguments": s.arguments, "numbers": s.numbers}
                        | ({"error": s.error} if s.error else {})
                        | ({"content": s.content[:200]} if s.kind == "done" else {})
                        for s in result.steps
                    ],
                }
        row["ctx_chars"] = sum(len(h.text) for h in hits[: settings.top_k])
        if item.source_ids:
            retrieved = [h.source_ids for h in hits]
            for k in ks:
                row[f"recall@{k}"] = recall_at_k(retrieved, item.source_ids, k)
            row["mrr"] = reciprocal_rank(retrieved, item.source_ids)
        rows.append(row)
        if report:
            report(progress_line(row, number, len(items), time.perf_counter() - started))
    # Średnie osobno dla każdego tagu (typ pytania: easy / multi / out_of_scope, korpus).
    tags = sorted({tag for row in rows for tag in row["tags"]})
    by_tag = {tag: summarize([r for r in rows if tag in r["tags"]], ks) for tag in tags}
    return {"rows": rows, "summary": summarize(rows, ks), "by_tag": by_tag}


def progress_line(row: dict[str, Any], number: int, total: int, elapsed_s: float) -> str:
    """Linia postępu po pytaniu: numer, id, czas odpowiedzi, wywołania narzędzi, szacunek końca."""
    line = f"[{number}/{total}] {row['id']}"
    if row.get("error"):
        line += f": błąd {row['error']}"
    elif row.get("latency_s") is not None:
        line += f": {row['latency_s']:.1f} s"
        if row.get("tool_calls") is not None:
            line += f", narzędzia: {row['tool_calls']}"
    remaining_s = elapsed_s / number * (total - number)
    if remaining_s:
        line += f" · zostało ok. {remaining_s / 60:.0f} min"
    return line


def chunk_position(hit: Hit) -> dict[str, Any]:
    """Chunk w wynikach: źródło i położenie w bloku zamiast tekstu (tekst odtwarza się z korpusu)."""
    return {
        "source_ids": hit.source_ids,
        "score": hit.score,
        "start": hit.metadata.get("start"),
        "length": hit.metadata.get("length"),
    }


def _mean(rows: list[dict[str, Any]], key: str) -> float | None:
    values = [float(r[key]) for r in rows if r.get(key) is not None]
    return round(statistics.mean(values), 3) if values else None


def summarize(rows: list[dict[str, Any]], ks: tuple[int, ...]) -> dict[str, Any]:
    """Średnie metryk po wszystkich pytaniach."""
    summary: dict[str, Any] = {"questions": len(rows)}
    keys = [
        "mrr",
        "ctx_chars",
        "retrieve_s",
        "refusal_ok",
        "citation_hit",
        "inline_cited",
        "latency_s",
        "tool_calls",
        "fragments",
        "context_recall",
    ]
    for key in [*(f"recall@{k}" for k in ks), *keys]:
        summary[key] = _mean(rows, key)
    return summary


def to_markdown(results: dict[str, Any], title: str) -> str:
    """Wyniki w Markdownie (do wklejenia w raport / slajdy): najpierw średnie, potem pytania."""
    rows, summary = results["rows"], results["summary"]
    cols = [c for c in summary if c != "questions" and summary[c] is not None]
    header = " | ".join(cols)
    lines = [f"# {title}", "", "## Średnie", "", f"| | pytań | {header} |"]
    lines.append("|" + "---|" * (len(cols) + 2))
    means = " | ".join(f"**{format_cell(summary[c])}**" for c in cols)
    lines.append(f"| **wszystkie** | {summary['questions']} | {means} |")
    for tag, tag_summary in results.get("by_tag", {}).items():
        values = " | ".join(format_cell(tag_summary[c]) for c in cols)
        lines.append(f"| {tag} | {tag_summary['questions']} | {values} |")
    lines += ["", "## Pytania", "", f"| id | pytanie | {header} |"]
    lines.append("|" + "---|" * (len(cols) + 2))
    for r in rows:
        values = " | ".join(format_cell(r.get(c)) for c in cols)
        lines.append(f"| {r['id']} | {r['question']} | {values} |")
    return "\n".join(lines) + "\n"


def format_cell(value: Any) -> str:
    """Wartość metryki jako krótki tekst (tabela w terminalu i w Markdownie)."""
    if value is None:
        return "–"
    if isinstance(value, bool):
        return "✓" if value else "✗"
    if isinstance(value, float):
        return f"{value:.0f}" if value >= 100 else f"{value:.2f}"
    return str(value)


def save_results(results: dict[str, Any], settings: Settings, out_dir: Path, label: str) -> Path:
    """Zapisuje wyniki do `eval/results/<timestamp>_<label>.json` (+ `.md`) i zwraca ścieżkę."""
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    path = out_dir / f"{stamp}_{label}.json"
    keys = ("llm_api_key", "embed_api_key", "judge_api_key", "judge_vertex_project")
    config = asdict(settings) | dict.fromkeys(keys, "***")
    path.write_text(
        json.dumps({"config": config, **results}, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    title = f"{label} · {settings.llm_model} · {stamp}"
    path.with_suffix(".md").write_text(to_markdown(results, title), encoding="utf-8")
    return path
