# Przebieg po poprawkach (E2)

Pełny pomiar systemu po przyjętych poprawkach E2 na złotym zestawie `eval/golden.jsonl`
(110 pytań): retrieval (recall@k, MRR) i generacja odpowiedzi (`--generate`), do porównania
z przebiegiem bazowym z [`eval/runs/e1/first_version/`](../../e1/first_version/README.md). Przyjęte poprawki
(kumulatywnie): usunięcie powtarzających się chunków, wyszukiwanie hybrydowe
(`RETRIEVAL=hybrid`), reranking (`RERANK_MODEL=BAAI/bge-reranker-v2-m3-int8`) i naprawa ligatur
(`FIX_PDF_LIGATURES=true`). Opis poprawek: [E2 – Poprawki](../../../../docs/e2-quality.md#poprawki).

Ustawienia aplikacji (modele, `TOP_K`, chunking, `RETRIEVAL`, `RERANK_MODEL`,
`FIX_PDF_LIGATURES`, temperature…) są w polu `config` pliku JSON. Indeks ten sam co w
[`eval/runs/e2/ligatures/`](../ligatures/README.md).

Trzy pytania (`missing-semester/debugging-profiling.md:multi-1`,
`mit-6-0001/MIT6_0001F16_Lec12.pdf:easy-2`, `mit-6-0001/MIT6_0001F16_Lec9.pdf:easy-1`)
w pierwszym przebiegu skończyły się błędem Ollamy („model runner has unexpectedly stopped”; w logach
Ollamy brak wolnej pamięci RAM). Uruchomiono je ponownie (`--golden` z tymi trzema pytaniami, ten sam
commit, indeks i `config`) i ich wiersze zastąpiły wiersze z błędem; średnie przeliczono.

Analiza pytań bez oczekiwanego źródła w kontekście, ze źródłem poza [1] i z błędną odpowiedzią
(wnioski dla E3): [`error_analysis.md`](error_analysis.md).

## Ocena przez sędziego

Wszystkie 110 odpowiedzi ocenił LLM-as-a-judge (`rag judge`) jednym przebiegiem z `seed` 0
(`*.judge-seed0.jsonl`), tak jak ustalono w kalibracji na E1.

| co | wartość |
|---|---|
| commit kodu sędziego | `8ffb04f` (bez zmian od kalibracji) |
| model | `gemini-3.5-flash-lite` (`model_version` w każdej ocenie), Vertex AI, lokalizacja `global` |
| thinking | `minimal` (API nie zgłosiło tokenów thinkingu) |
| data | 7 grudnia 2026 |

## Środowisko

| co | wartość |
|---|---|
| commit kodu | `267825f` |
| Ollama | 0.40.15 |
| LLM | `qwen3.5:4b` (Q4_K_M), digest `d8b0f5e9760c` |
| embedding | `qwen3-embedding:0.6b` (Q8_0), digest `ac6da0dfba84` |
| reranker | `BAAI/bge-reranker-v2-m3-int8` (FastEmbed, ONNX Runtime, CPU) |
| okno kontekstu (`OLLAMA_CONTEXT_LENGTH`) | 8192 |
| sprzęt | GPU NVIDIA (CUDA) z 6 GB VRAM, 8 GB RAM i 8 rdzeni CPU dla WSL2 |
| system | Windows 11 + WSL2 (Ubuntu 24.04) |
| data | 7 grudnia 2026 |
