# Reranking cross-encoderem (E2)

Trzecia poprawka retrievalu w E2: 20 kandydatów z retrievalu (`RETRIEVAL_CANDIDATES`) przesortowuje
cross-encoder `BAAI/bge-reranker-v2-m3-int8` (`RERANK_MODEL`, FastEmbed na CPU), a do kontekstu
trafia top-k z nowej kolejności. Opis zmiany i wnioski:
[README – Poprawki](../../README.md#poprawki).

Przebiegi mierzą tylko retrieval (`make eval`, bez `--generate`): recall@k, MRR, rozmiar kontekstu
i czas retrievalu (z rerankingiem) na złotym zestawie `eval/golden.jsonl` (110 pytań). Ustawienia
aplikacji (modele, `TOP_K`, chunking, `RETRIEVAL`, `RERANK_MODEL`…) są w polu `config` pliku JSON.

| plik | `RETRIEVAL` | po co |
|---|---|---|
| `20261206-195139_golden_docs_hybrid_rerank.json` | `hybrid` | mierzona poprawka (kumulatywnie, na przyjętym [`hybrid`](../hybrid/README.md)) |
| `20261206-193115_golden_docs_rerank.json` | `dense` | dodatkowo: reranking bez BM25 |

Indeks ten sam co w [`eval/hybrid/`](../hybrid/README.md). Przebiegi wykonano na kodzie przed
commitem `93c13f0`, który ten kod zawiera bez zmian (po pomiarze nie zmieniono żadnego pliku
w `src/`).

## Środowisko

| co | wartość |
|---|---|
| commit kodu | `93c13f0` |
| Ollama | 0.40.16 |
| LLM | nieużywany (bez `--generate`) |
| embedding | `qwen3-embedding:0.6b` (Q8_0), digest `ac6da0dfba84` |
| reranker | `BAAI/bge-reranker-v2-m3-int8` (FastEmbed, ONNX Runtime, CPU) |
| sprzęt | GPU NVIDIA (CUDA) z 6 GB VRAM, 6 GB RAM i 4 rdzenie CPU dla WSL2 |
| system | Windows 11 + WSL2 (Ubuntu 24.04) |
| data | 6 grudnia 2026 |
