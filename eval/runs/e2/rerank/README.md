# Reranking cross-encoderem (E2)

Trzecia poprawka retrievalu w E2: 20 kandydatów z retrievalu (`RETRIEVAL_CANDIDATES`) przesortowuje
cross-encoder `BAAI/bge-reranker-v2-m3-int8` (`RERANK_MODEL`, FastEmbed na CPU), a do kontekstu
trafia top-k z nowej kolejności. Opis zmiany i wnioski:
[E2 – Poprawki](../../../../docs/e2-quality.md#poprawki).

Przebiegi mierzą tylko retrieval (`make eval`, bez `--generate`): recall@k, MRR, rozmiar kontekstu
i czas retrievalu (z rerankingiem) na złotym zestawie `eval/golden.jsonl` (110 pytań). Ustawienia
aplikacji (modele, `TOP_K`, chunking, `RETRIEVAL`, `RERANK_MODEL`…) są w polu `config` pliku JSON.

| plik | `RETRIEVAL` | po co |
|---|---|---|
| `20261207-154317_golden_docs_hybrid_rerank.json` | `hybrid` | mierzona poprawka (kumulatywnie, na przyjętym [`hybrid`](../hybrid/README.md)) |
| `20261207-155715_golden_docs_rerank.json` | `dense` | dodatkowo: reranking bez BM25 |

Indeks i środowisko te same co w [`eval/runs/e2/hybrid/`](../hybrid/README.md). Przebiegi powtórzono w tym
środowisku, bo pierwszy pomiar (Ollama 0.40.16, inna konfiguracja sprzętu) dawał nieco inne
embeddingi, a więc i innych kandydatów do rerankingu.

## Środowisko

| co | wartość |
|---|---|
| commit kodu | `d02c5af` |
| Ollama | 0.40.15 |
| LLM | nieużywany (bez `--generate`) |
| embedding | `qwen3-embedding:0.6b` (Q8_0), digest `ac6da0dfba84` |
| reranker | `BAAI/bge-reranker-v2-m3-int8` (FastEmbed, ONNX Runtime, CPU) |
| sprzęt | GPU NVIDIA (CUDA) z 6 GB VRAM, 8 GB RAM i 8 rdzeni CPU dla WSL2 |
| system | Windows 11 + WSL2 (Ubuntu 24.04) |
| data | 7 grudnia 2026 |
