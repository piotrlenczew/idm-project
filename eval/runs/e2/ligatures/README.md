# Naprawa zepsutych ligatur w PDF-ach (E2)

Czwarta poprawka w E2: w części PDF-ów MIT 6.0001 ligatury „ti” i „ft” wyciągają się jako
pojedyncze znaki (`operaAons`, `func!on`). `FIX_PDF_LIGATURES=true` uczy się zamian dla każdego
PDF-a ze słownika całego korpusu i naprawia słowa przed chunkingiem. Opis zmiany i wnioski:
[E2 – Poprawki](../../../../docs/e2-quality.md#poprawki).

Przebieg mierzy tylko retrieval (`make eval`, bez `--generate`): recall@k, MRR, rozmiar kontekstu
i czas retrievalu na złotym zestawie `eval/golden.jsonl` (110 pytań). Ustawienia aplikacji
(modele, `TOP_K`, chunking, `RETRIEVAL`, `RERANK_MODEL`, `FIX_PDF_LIGATURES`…) są w polu `config`
pliku JSON.

| plik | ustawienia | po co |
|---|---|---|
| `20261207-161957_golden_docs_hybrid_rerank.json` | `RETRIEVAL=hybrid`, reranking, `FIX_PDF_LIGATURES=true` | mierzona poprawka (kumulatywnie, na przyjętym [`rerank`](../rerank/README.md)) |

Zamiany dotyczą 4 PDF-ów (`Lec6`, `Lec10`, `Lec11`, `Lec12`; podgląd:
`uv run python scripts/show_blocks.py --ligatures`). Podział na bloki i `source_ids` się nie
zmieniają, zmienia się tylko tekst bloków, więc przed przebiegiem indeks zbudowano od nowa
(`FIX_PDF_LIGATURES=true make ingest ARGS=--recreate`). Środowisko to samo co w
[`eval/runs/e2/rerank/`](../rerank/README.md).

## Środowisko

| co | wartość |
|---|---|
| commit kodu | `724c346` |
| Ollama | 0.40.15 |
| LLM | nieużywany (bez `--generate`) |
| embedding | `qwen3-embedding:0.6b` (Q8_0), digest `ac6da0dfba84` |
| reranker | `BAAI/bge-reranker-v2-m3-int8` (FastEmbed, ONNX Runtime, CPU) |
| sprzęt | GPU NVIDIA (CUDA) z 6 GB VRAM, 8 GB RAM i 8 rdzeni CPU dla WSL2 |
| system | Windows 11 + WSL2 (Ubuntu 24.04) |
| data | 7 grudnia 2026 |
