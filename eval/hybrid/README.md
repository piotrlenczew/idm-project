# Wyszukiwanie hybrydowe: embeddingi + BM25 (E2)

Druga poprawka retrievalu w E2: do wyszukiwania po embeddingach (`dense`) dochodzi wyszukiwanie
leksykalne BM25, a obie listy kandydatów łączy fuzja RRF (`RETRIEVAL=hybrid`). Opis zmiany
i wnioski: [README – Poprawki](../../README.md#poprawki).

Przebiegi mierzą tylko retrieval (`make eval`, bez `--generate`): recall@k, MRR, rozmiar kontekstu
i czas retrievalu na złotym zestawie `eval/golden.jsonl` (110 pytań). Ustawienia aplikacji
(modele, `TOP_K`, chunking, `RETRIEVAL`…) są w polu `config` pliku JSON.

| plik | `RETRIEVAL` | po co |
|---|---|---|
| `20261206-190837_golden_docs.json` | `dense` | punkt odniesienia na nowym indeksie i aktualnym złotym zestawie |
| `20261206-190924_golden_docs_hybrid.json` | `hybrid` | mierzona poprawka |
| `20261206-190624_golden_docs_bm25.json` | `bm25` | dodatkowo: sam BM25, bez embeddingów |

Punkt odniesienia zmierzono ponownie, bo od przebiegu
[`chunk_cleanup`](../chunk_cleanup/README.md) zmieniła się treść pytania
`mit-6-0001/MIT6_0001F16_Lec12.pdf:multi-1` („bisection sort” → „bisection search”). Poza nim
wyniki `dense` są identyczne z `chunk_cleanup`.

Przed przebiegami indeks zbudowano od nowa (`make ingest ARGS=--recreate`, `CHUNK_SIZE=600`,
`CHUNK_OVERLAP=100`), bo kolekcja potrzebuje wektora sparse `bm25`. Zestaw chunków się nie zmienił
(969 chunków, te same teksty i `source_ids`).

Przebiegi wykonano na kodzie przed commitem `93c13f0`, który ten kod zawiera bez zmian (po
pomiarze nie zmieniono żadnego pliku w `src/`).

## Środowisko

| co | wartość |
|---|---|
| commit kodu | `93c13f0` |
| Ollama | 0.40.16 |
| LLM | nieużywany (bez `--generate`) |
| embedding | `qwen3-embedding:0.6b` (Q8_0), digest `ac6da0dfba84` |
| sprzęt | GPU NVIDIA (CUDA) z 6 GB VRAM, 6 GB RAM i 4 rdzenie CPU dla WSL2 |
| system | Windows 11 + WSL2 (Ubuntu 24.04) |
| data | 6 grudnia 2026 |
