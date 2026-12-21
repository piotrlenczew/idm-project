# Agent ze startowym retrievalem i poprawionym promptem odpowiedzi (E3, wersja końcowa)

Pełny pomiar agenta `assisted` (`rag eval --agent`) z drugą wersją promptu odpowiedzi
(`SYSTEM_PROMPT` w `rag.generation.generate`). Wszystko poza promptem jak w
[`eval/runs/e3/agent/`](../agent/README.md).

Prompt względem `eval/runs/e3/agent/` (pierwsza, odrzucona próba:
[`eval/runs/e3/answer_prompt/`](../answer_prompt/README.md)) – bez reguły „zacznij od
bezpośredniej odpowiedzi”, która skracała odpowiedzi:
- „Answer every part of the question. Do not add conclusions that are not in the fragments.”
- odpowiedź może być w tytule slajdu, liście albo przykładzie kodu – jeśli fragmenty dotyczą
  pytania, odpowiadaj z nich;
- odmowa tylko wtedy, gdy żaden fragment nie dotyczy pytania, bez omawiania fragmentów;
- numery w polu `citations`, nie w tekście; przykład w nawiasach zamiast w cudzysłowach.

Ustawienia aplikacji są w polu `config` pliku JSON (bez zmian względem `eval/runs/e3/agent/`).

| plik | co zawiera |
|---|---|
| `20261221-235302_golden_docs_hybrid_rerank_agent_qwen3.5-4b.json` | retrieval, odpowiedzi i ślad agenta dla 110 pytań |
| `20261221-235302_golden_docs_hybrid_rerank_agent_qwen3.5-4b.judge-seed0.jsonl` | oceny sędziego |

Pięć pytań (`missing-semester/debugging-profiling.md:easy-4`, `mit-6-0001/MIT6_0001F16_Lec1.pdf:easy-2`,
`mit-6-0001/MIT6_0001F16_Lec11.pdf:multi-1`, `mit-6-0001/MIT6_0001F16_Lec6.pdf:easy-4`,
`out_of_scope-6`) skończyło się błędem Ollamy („model runner has unexpectedly stopped”, brak
pamięci). Uruchomiono je ponownie (`--golden` z tymi pytaniami, ten sam kod, indeks i `config`);
ich wiersze zastąpiły wiersze z błędem, a średnie przeliczono.

## Wyniki

| | `agent` (stary prompt) | nowy prompt |
|---|---|---|
| sędzia: poprawna / błędna / poprawna_odmowa | 94 / 6 / 10 | 96 / 4 / 10 |
| – easy (80) | 76 / 4 / – | 78 / 2 / – |
| – multi (20) | 18 / 2 / – | 18 / 2 / – |
| context_recall | 0.96 | 0.96 |
| inline_cited | 0.91 | 0.97 |
| latencja odpowiedzi | 15.6 s | 18.9 s |

- Retrieval i fragmenty startowe są identyczne we wszystkich 110 pytaniach; identycznych
  odpowiedzi jest 22.
- Zmieniły się 2 oceny, obie na lepsze, a żadna na gorsze:
  - `command-line-environment.md:easy-4` – odpowiedź wyjaśnia, że działa to dzięki local forward
    z portu 9999 na 8888 (wcześniej pomijała ten krok);
  - `Lec12.pdf:easy-2` – zniknął sprzeczny wniosek, że binary search nigdy nie jest lepszy.
- Nadal błędne: `Lec10.pdf:easy-3` (model pisze, że złożoność nie jest podana wprost),
  `Lec2.pdf:easy-2`, `command-line-environment.md:multi-1`, `Lec1.pdf:multi-1`.
- Różnica 2 pytań jest na granicy szumu jednego przebiegu, ale obie poprawki wynikają z treści
  odpowiedzi, a nie ze zmiany oceny sędziego.

## Ocena przez sędziego

| co | wartość |
|---|---|
| commit kodu sędziego | `8ffb04f` (od kalibracji zmieniły się tylko importy po przeniesieniu do `rag.evaluation` w `2c3306c`) |
| model | `gemini-3.5-flash-lite` (`model_version` w każdej ocenie), Vertex AI, lokalizacja `global` |
| seed | 0 |
| data | 21 grudnia 2026 |

## Środowisko

| co | wartość |
|---|---|
| commit kodu | `3bca62f` (rerun pięciu pytań na `a066438` – zmiana tylko w dokumentacji) |
| Ollama | 0.40.15 |
| LLM | `qwen3.5:4b` (Q4_K_M), digest `d8b0f5e9760c` |
| embedding | `qwen3-embedding:0.6b` (Q8_0), digest `ac6da0dfba84` |
| reranker | `BAAI/bge-reranker-v2-m3-int8` (FastEmbed, ONNX Runtime, CPU) |
| okno kontekstu (`OLLAMA_CONTEXT_LENGTH`) | 8192 |
| sprzęt | GPU NVIDIA (CUDA) z 6 GB VRAM, 8 GB RAM i 8 rdzeni CPU dla WSL2 |
| system | Windows 11 + WSL2 (Ubuntu 24.04) |
| data | 21 grudnia 2026 |
