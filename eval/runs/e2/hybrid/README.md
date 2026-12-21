# Wyszukiwanie hybrydowe: embeddingi + BM25 (E2)

Druga poprawka retrievalu w E2: do wyszukiwania po embeddingach (`dense`) dochodzi wyszukiwanie
leksykalne BM25, a obie listy kandydatów łączy fuzja RRF (`RETRIEVAL=hybrid`). Opis zmiany
i wnioski: [E2 – Poprawki](../../../../docs/e2-quality.md#poprawki).

Przebiegi mierzą tylko retrieval (`make eval`, bez `--generate`): recall@k, MRR, rozmiar kontekstu
i czas retrievalu na złotym zestawie `eval/golden.jsonl` (110 pytań). Ustawienia aplikacji
(modele, `TOP_K`, chunking, `RETRIEVAL`…) są w polu `config` pliku JSON.

| plik | `RETRIEVAL` | po co |
|---|---|---|
| `20261207-130836_golden_docs.json` | `dense` | punkt odniesienia na nowym indeksie |
| `20261207-130852_golden_docs_hybrid.json` | `hybrid` | mierzona poprawka |
| `20261207-130900_golden_docs_bm25.json` | `bm25` | dodatkowo: sam BM25, bez embeddingów |

Przed przebiegami indeks zbudowano od nowa (`make ingest ARGS=--recreate`, `CHUNK_SIZE=600`,
`CHUNK_OVERLAP=100`), bo kolekcja potrzebuje wektora sparse `bm25`. Zestaw chunków się nie zmienił
(969 chunków, te same teksty i `source_ids`), a przebieg `dense` jest identyczny z
[`chunk_cleanup`](../chunk_cleanup/README.md) (te same chunki, kolejność i wyniki w każdym pytaniu).

Przebiegi powtórzono w tym samym środowisku co `chunk_cleanup`. Pierwszy pomiar (Ollama 0.40.16,
inna konfiguracja sprzętu) dał nieco inne wyniki embeddingów – różnice score do ~0,01, przez co
zmieniła się kolejność chunków w części pytań (recall@3 `dense` 0.850 zamiast 0.845, `hybrid`
0.865 zamiast 0.870). Sam BM25, który nie używa embeddingów, wyszedł w obu pomiarach identycznie.

## Środowisko

| co | wartość |
|---|---|
| commit kodu | `e2f413b` |
| Ollama | 0.40.15 |
| LLM | nieużywany (bez `--generate`) |
| embedding | `qwen3-embedding:0.6b` (Q8_0), digest `ac6da0dfba84` |
| sprzęt | GPU NVIDIA (CUDA) z 6 GB VRAM, 8 GB RAM i 8 rdzeni CPU dla WSL2 |
| system | Windows 11 + WSL2 (Ubuntu 24.04) |
| data | 7 grudnia 2026 |
