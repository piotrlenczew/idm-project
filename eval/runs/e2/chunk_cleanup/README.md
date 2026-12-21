# Usunięcie powtarzających się chunków (E2)

Pierwsza poprawka retrievalu w E2: z indeksu znikają chunki, które powtarzają tekst innego
chunka – całe bloki identyczne słowo w słowo z wcześniejszym (np. strona licencyjna OCW na końcu
każdego z 12 PDF-ów) albo chunki w całości mieszczące się w overlapie następnego chunka (np. sam
nagłówek przed długim akapitem). Bloki i `source_ids` się nie zmieniają. Opis zmiany i wnioski:
[E2 – Poprawki](../../../../docs/e2-quality.md#poprawki).

Przebieg zmierzono na commicie `5fad016`, w którym deduplikacja porównywała teksty chunków. Późniejsza
wersja porównuje całe bloki i daje w tym korpusie identyczny zbiór chunków (tekst, `source_ids`,
`start`, `length`), więc wyniki są aktualne.

Przebieg mierzy tylko retrieval (`make eval`, bez `--generate`): recall@k, MRR i rozmiar kontekstu
na złotym zestawie `eval/golden.jsonl` (110 pytań). Punkt odniesienia to przebieg bazowy
z [`eval/runs/e1/first_version/`](../../e1/first_version/README.md) – te same ustawienia retrievalu (różnią się
tylko pola sędziego w `config`, które nie wpływają na retrieval).

Ustawienia aplikacji (modele, `TOP_K`, chunking…) są w polu `config` pliku JSON. Przed przebiegiem
indeks zbudowano od nowa (`make ingest ARGS=--recreate`), bo zmieniły się `chunk_index`, a z nimi
id punktów w Qdrancie.

## Środowisko

| co | wartość |
|---|---|
| commit kodu | `5fad016` |
| Ollama | 0.40.15 |
| LLM | nieużywany (bez `--generate`) |
| embedding | `qwen3-embedding:0.6b` (Q8_0), digest `ac6da0dfba84` |
| sprzęt | GPU NVIDIA (CUDA) z 6 GB VRAM, 8 GB RAM dla WSL2 |
| system | Windows 11 + WSL2 (Ubuntu 24.04) |
| data | 3 grudnia 2026 |
