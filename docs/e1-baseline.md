# Etap 1: system bazowy

## Temat i dane

System pomaga uczyć się z dostarczonych materiałów: student zadaje pytanie po angielsku,
a aplikacja odpowiada na podstawie fragmentów materiałów i wskazuje je jako źródła (`[n]`).
Gdy materiały nie zawierają odpowiedzi, odmawia zamiast zgadywać. Przykładowe materiały to
notatki z 9 wykładów Missing Semester 2026 (Markdown) i slajdy z 12 wykładów MIT 6.0001 (PDF) –
dwa różne formaty i dwa różne style tekstu (ciągła proza vs krótkie punkty na slajdach)
([Dane](../README.md#dane)). Projekt nie używa fine-tuningu – modelem bazowym jest
`qwen3.5:4b` z promptem.

## Zadanie agenta w E3

Agent dostaje te same pytania co system bazowy, ale sam decyduje, jak szukać w materiałach.
Planowane narzędzia, każde wymierzone w słabość widoczną w pomiarze bazowym:

| narzędzie | co robi | co ma poprawić |
|---|---|---|
| `search_docs(query, k, course?, lecture?)` | wyszukiwanie semantyczne z opcjonalnym filtrem po kursie / wykładzie | trafienia z niewłaściwego kursu, recall@1 |
| `keyword_search(query)` | wyszukiwanie leksykalne (BM25) | pytania o konkretne komendy i flagi (`git stash`, `-fsanitize=thread`) |
| `read_source(source_id)` | cała sekcja / strona PDF zamiast pojedynczego chunka | pytania `multi`, ucięte chunki |
| `list_sources(course?)` | spis wykładów i sekcji | wybór filtra, odmowa na pytania spoza materiałów |

Porównanie z E2 na tym samym zestawie: te same metryki i ręczna ocena, a dodatkowo liczba
i rodzaj wywołań narzędzi oraz czas odpowiedzi.

## Działający start

Pytanie przechodzi przez cały system zgodnie z [Uruchomieniem](../README.md#uruchomienie):
`make check` → `make ingest` (materiały z `data/raw/`, bez próbek startera) → `make ask`.
Zmiany względem startera potrzebne do własnych danych:
- `scripts/fetch_corpus.py` pobiera materiały do `DATA_DIR` (wersja Missing Semester przypięta
  do commita, żeby korpus był powtarzalny),
- ingest obsługuje kilka korpusów w podkatalogach `DATA_DIR`, a `source_ids` zawierają ścieżkę
  względem niego (`mit-6-0001/MIT6_0001F16_Lec1.pdf#p3`); Markdown parsuje biblioteka, a powtórzone
  nagłówki dostają numer (`#Debugging (2)`), żeby źródła były jednoznaczne,
- prompty i komunikaty, które widzi model, są po angielsku – tak jak materiały i pytania,
- `scripts/show_blocks.py` pokazuje wynik parsowania przed chunkingiem (bez Ollamy i Qdranta).

## Przykłady testowe

110 pytań w `eval/golden.jsonl`: 80 łatwych, 20 wymagających dwóch fragmentów i 10 spoza
materiałów ([Zbiór testowy](evaluation.md#zbiór-testowy)). Każde ma oczekiwaną odpowiedź i oczekiwane źródła
(`source_ids`). Pytania powstały przed pierwszym uruchomieniem systemu na tych materiałach,
pisane własnymi słowami, a nie zdaniami z materiałów. Po pomiarze poprawiliśmy tylko usterki
w samym zestawie (ucięte pytania i odpowiedzi, literówki, błędny termin w pytaniu), a nie
oczekiwane wyniki pod odpowiedzi systemu.

## Pomiar bazowy

Przebieg zapisany w [`eval/runs/e1/first_version/`](../eval/runs/e1/first_version/README.md) (wyniki, ustawienia
w polu `config`, ręczne oceny i środowisko). Konfiguracja: `qwen3.5:4b`, embedding
`qwen3-embedding:0.6b`, chunking `recursive` (600 znaków, overlap 100), `TOP_K=4`, temperature 0.
`TOP_K=4` i `CHUNK_SIZE=600` to zalecenia startera dla laptopa z 8 GB RAM i `qwen3.5:4b` (profil S
w [wymaganiach sprzętowych](starter.md#wymagania-sprzętowe)).
Wartości domyślne z `.env.example` to konfiguracja końcowa E2 (te same `TOP_K` i chunking, ale
z poprawkami E2) – żeby odtworzyć pomiar E1, wyłącz poprawki w `.env` (`RETRIEVAL=dense`,
`RERANK_MODEL=` – puste, `FIX_PDF_LIGATURES=false`) i zrób `make ingest ARGS=--recreate`.

Metryki automatyczne:

| | pytań | recall@1 | recall@5 | MRR | refusal_ok | citation_hit | inline_cited | kontekst [znaki] | czas [s] |
|---|---|---|---|---|---|---|---|---|---|
| **wszystkie** | 110 | 0.67 | 0.89 | 0.82 | 0.94 | 0.87 | 0.65 | 1436 | 3.04 |
| easy | 80 | 0.74 | 0.96 | 0.83 | 0.96 | 0.89 | 0.61 | 1466 | 3.14 |
| multi | 20 | 0.38 | 0.60 | 0.79 | 0.90 | 0.80 | 0.80 | 1296 | 3.23 |
| out_of_scope | 10 | – | – | – | 0.80 | – | – | 1478 | 1.83 |
| Missing Semester | 50 | 0.77 | 0.94 | 0.89 | 0.96 | 0.92 | 0.72 | 1650 | 2.99 |
| MIT 6.0001 | 50 | 0.56 | 0.84 | 0.75 | 0.94 | 0.82 | 0.58 | 1214 | 3.33 |

Ręczna ocena poprawności (wszystkie 110 pytań):

| | ocenionych | poprawna | błędna | poprawna odmowa |
|---|---|---|---|---|
| **wszystkie** | 110 | 81 (74%) | 19 (17%) | 10 (9%) |
| easy | 80 | 72 (90%) | 8 (10%) | – |
| multi | 20 | 9 (45%) | 11 (55%) | – |
| out_of_scope | 10 | – | – | 10 (100%) |
| Missing Semester | 50 | 42 (84%) | 8 (16%) | – |
| MIT 6.0001 | 50 | 39 (78%) | 11 (22%) | – |

Wnioski (kierunki dla E2):
- **pytania `multi`** to najsłabszy punkt (45% poprawnych): drugi oczekiwany fragment zwykle nie
  trafia do kontekstu (recall@5 = 0.60); miejsce zajmują strony tytułowe PDF-ów i nakładające się
  chunki z tej samej strony,
- **PDF-y** wypadają gorzej w retrievalu (recall@1 0.56 vs 0.77): parsowanie gubi ligatury
  („Ame” zamiast „time”), indeksy górne (`O(nc)` zamiast O(n^c)) i miesza kolumny,
- **odmowy** są poprawne we wszystkich 10 przypadkach, ale automatyczne `refusal_ok` daje 0.80 –
  model czasem odmawia w tekście, a mimo to podaje cytowania (odmowa jest wykrywana po pustej
  liście cytowań),
- **błędy rozumowania** przy dobrym kontekście są rzadkie (np. odwrócenie kierunku „for → while”),
  a znaczniki `[n]` w tekście ma tylko 65% odpowiedzi.
