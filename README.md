# idm-project

Aplikacja wspierająca naukę na podstawie dostarczonych materiałów: odpowiada na pytania, opierając
twierdzenia modelu na cytowanych fragmentach źródeł. Działa lokalnie (Ollama + Qdrant) i jest używana
z terminala.

Projekt zespołowy na kurs **Inżynieria dużych modeli językowych** (WEiTI PW).

## Autorzy

- Piotr Lenczewski
- Jakub Pęk

## Cel

Etapy projektu:

1. **E1 – system bazowy** (zrobione, [opis niżej](#etap-1-system-bazowy)): działający end-to-end
   na przykładowych materiałach, zestaw testowy (110 pytań) i pierwszy pomiar,
2. **E2 – poprawa jakości** (zrobione, [opis niżej](#etap-2-poprawa-jakości)): automatyczna ocena
   odpowiedzi (LLM-as-a-judge), poprawki retrievalu, chunkingu i parsowania PDF (usunięcie
   powtarzających się chunków, wyszukiwanie hybrydowe, reranking, naprawa ligatur; prompt bez
   zmian); pomiar na tym samym zestawie i porównanie z E1,
3. **E3 – agent z tool callingiem**: model sam wybiera narzędzia; porównanie z E2 na tym samym
   zestawie.

## Uruchomienie

Wymagania: [Ollama](https://ollama.com/) zainstalowana natywnie (nie w Dockerze) z oknem kontekstu
`OLLAMA_CONTEXT_LENGTH=8192` (jak je ustawić:
[README startera](README.starter.md#okno-kontekstu-ollamy--koniecznie-przeczytaj)), Docker (Qdrant)
i [uv](https://docs.astral.sh/uv/).

```bash
make setup                              # zależności (uv) i .env z .env.example
make pull                               # modele Ollamy z .env
make up                                 # Qdrant w Dockerze
make check                              # smoke test: Ollama, modele, Qdrant, embedding, RAG, tool calling
uv run python scripts/fetch_corpus.py   # pobranie materiałów do data/raw/
make ingest                             # chunking, embedding i zapis do Qdranta
make ask Q="What is the difference between git fetch and git pull?"
```

Domyślna konfiguracja to końcowa wersja E2 z rerankingiem: pierwsze zapytanie pobiera model
rerankera (~0,6 GB do `.cache/fastembed/`), a odpowiedź trwa ok. 11 s (reranking na CPU).
Szybciej, kosztem jakości retrievalu: puste `RERANK_MODEL=` w `.env` ([Poprawki](#poprawki)).

Na słabym GPU z małą ilością VRAM Ollama może przerywać generację błędem
`CUDA error: the launch timed out` (watchdog GPU w Windows). Wtedy pomaga uruchomienie Ollamy
na CPU (`CUDA_VISIBLE_DEVICES=-1` w środowisku usługi Ollamy) – wolniej, ale stabilnie.

## Dane

Przykładowy zestaw materiałów do nauki to dwa kursy MIT. Pliki nie są w repozytorium, pobiera je
`scripts/fetch_corpus.py` do katalogu `DATA_DIR` (domyślnie `data/raw/`):

```bash
uv run python scripts/fetch_corpus.py
```

- [Missing Semester 2026](https://missing.csail.mit.edu/2026/) (MIT): 9 wykładów, notatki w Markdownie
  z repozytorium [missing-semester/missing-semester](https://github.com/missing-semester/missing-semester).
- [6.0001 Introduction to Computer Science and Programming in Python](https://ocw.mit.edu/courses/6-0001-introduction-to-computer-science-and-programming-in-python-fall-2016/)
  (MIT OpenCourseWare, jesień 2016): slajdy 12 wykładów w PDF.

Materiały są udostępnione na licencji
[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) i są własnością ich autorów.
Używamy ich wyłącznie niekomercyjnie, do celów tego projektu.

## Zbiór testowy

Plik `eval/golden.jsonl` to zestaw pytań do ewaluacji aplikacji na przykładowych materiałach.
Zawiera 110 pytań po angielsku:

| typ | opis | Missing Semester | MIT 6.0001 | razem |
|---|---|---|---|---|
| `easy` | odpowiedź w jednym fragmencie (sekcji / stronie) | 40 | 40 | 80 |
| `multi` | odpowiedź wymaga dwóch fragmentów z tego samego wykładu | 10 | 10 | 20 |
| `out_of_scope` | odpowiedzi nie ma w materiałach, model powinien odmówić | – | – | 10 |

W każdym kursie pytania danego typu są rozdzielone po równo między wykłady, a pytania, które nie
dzielą się równo, trafiają do wykładów z najdłuższym tekstem.

Jak powstał: skrypt `scripts/build_golden.py` losuje fragment (lub dwa) z wykładu zgodnie z
powyższym rozkładem. Autor czyta go i pisze pytanie oraz odpowiedź własnymi słowami, a jeśli
fragment się nie nadaje, losuje inny albo odkłada go na później. Pytania spoza materiałów
pisze bez losowania.

```bash
uv run python scripts/build_golden.py
```

Format linii: `{"id", "question", "answer", "source_ids", "tags"}`:
- `id` – plik, typ i numer pytania tego typu w pliku, np. `missing-semester/version-control.md:easy-2`,
  `mit-6-0001/MIT6_0001F16_Lec3.pdf:multi-1`, `out_of_scope-4`,
- `source_ids` – fragmenty źródła (np. `missing-semester/version-control.md#Basics`, `mit-6-0001/MIT6_0001F16_Lec3.pdf#p7`);
  sekcja, której nagłówek powtarza się w pliku, ma numer (`debugging-profiling.md#Debugging (2)`),
- `tags` – typ pytania i korpus (`missing-semester` / `mit-6-0001`), np. `["easy", "mit-6-0001"]`;
  pytania `out_of_scope` mają tylko typ.

## Ewaluacja

Działanie aplikacji mierzymy na zbiorze testowym na trzech poziomach: czy retrieval znajduje
właściwe fragmenty, jak model korzysta z kontekstu i czy odpowiedź jest poprawna.

```bash
make eval ARGS=--generate   # uv run rag eval --generate
make eval ARGS=--agent      # to samo, ale odpowiedzi z agenta (E3)
```

Dla każdego pytania przebieg zapisuje odpowiedź modelu, numery cytowanych fragmentów, pobrane
fragmenty (źródło, podobieństwo i położenie w tekście) oraz metryki:

| metryka | co mierzy |
|---|---|
| `recall@k` (k = 1, 3, 5) | jaka część oczekiwanych źródeł jest wśród k pobranych fragmentów |
| `mrr` | 1 / pozycja pierwszego fragmentu z oczekiwanego źródła (0, gdy go nie ma) |
| `ctx_chars` | ile znaków kontekstu dostaje model (przy porównaniach recall ma sens tylko obok tego budżetu) |
| `refusal_ok` | czy model odpowiedział na pytanie z materiałów i odmówił na pytanie spoza nich (odmowa = brak cytowań) |
| `citation_hit` | czy wśród cytowanych fragmentów jest oczekiwane źródło |
| `inline_cited` | czy odpowiedź ma w tekście znaczniki źródeł `[n]` |
| `latency_s` | czas retrievalu i generacji |

Metryki retrievalu i cytowań liczone są tylko dla pytań z materiałów. Wyniki trafiają do
`eval/results/<czas>_<zbiór>_<kolekcja>_<model>.json` (wszystko, razem z ustawieniami w polu
`config`) i `.md` (tabela): najpierw średnie – łącznie i dla każdego tagu (typ pytania i korpus) –
potem wyniki pytań. Przebiegi, które zostają w repozytorium, leżą w osobnych katalogach
w `eval/runs/<etap>/` (`e1`, `e2`, `e3`, np. `eval/runs/e1/first_version/`) z krótkim
`README.md` opisującym przebieg i środowisko.

Poprawność odpowiedzi oceniają ludzie, porównując odpowiedź modelu z oczekiwaną:
`poprawna` / `błędna` / `poprawna_odmowa` (odmowa na pytanie spoza materiałów; odmowa na pytanie,
na które materiały odpowiadają, jest `błędna`). Skrypt pokazuje pytanie, oczekiwaną odpowiedź,
odpowiedź modelu i tekst cytowanych fragmentów:

```bash
uv run python scripts/grade_answers.py eval/runs/e1/first_version/<wyniki>.json
```

Oceny trafiają od razu do pliku obok wyników (`<wyniki>.grades.jsonl`, linia
`{"id", "grade", "note"}`), a kolejne uruchomienie pokazuje tylko pytania jeszcze nieocenione. `--summary` zlicza oceny łącznie i dla każdego tagu.

### LLM-as-a-judge

W kolejnych etapach odpowiedzi ocenia automatycznie sędzia – Gemini przez natywne API
(`google-genai`), z tymi samymi ocenami co ocena ręczna:

```bash
make judge ARGS="eval/runs/e1/first_version/<wyniki>.json --seed 0"   # uv run rag judge <wyniki>.json --seed 0
```

- Pytania z materiałów: sędzia dostaje pytanie, odpowiedź wzorcową i odpowiedź modelu. Pytanie
  wyznacza, czego wymagamy, a wzorzec – co jest prawdą. `poprawna`: każda część pytania ma
  odpowiedź zgodną co do sensu ze wzorcem (mniej szczegółów albo dodatkowe poprawne informacje są
  akceptowalne). `błędna`: sprzeczność ze wzorcem w czymś, o co pytano, pominięta część pytania,
  odmowa albo odpowiedź urwana.
- Pytania spoza materiałów: sędzia sprawdza tylko, czy model odmówił (`poprawna_odmowa` /
  `błędna`) – także wtedy, gdy mimo odmowy coś zacytował (`refusal_ok` liczy to jako odpowiedź).
- Sędzia najpierw pisze krótkie uzasadnienie, potem decyzję; uzasadnienie trafia do `note`.

Oceny trafiają do `<wyniki>.judge-seed<N>.jsonl` (format pliku ocen ręcznych plus
`model_version`, `seed` i tokeny), a kolejne uruchomienie z tym samym `seed` ocenia tylko brakujące
pytania. Na koniec komenda zlicza oceny łącznie i dla każdego tagu oraz zużyte tokeny.

Powtarzalność: od Gemini 3.5 Flash-Lite `temperature` jest ignorowana, a thinkingu nie da się
wyłączyć, więc sędzia używa najniższego poziomu thinkingu i stałego `seed`. `seed` ustala
losowanie, ale nie gwarantuje identycznego wyniku (różnice numeryczne po stronie serwera) – dlatego
przy każdej ocenie zapisujemy `seed` i wersję modelu, a pliki ocen są źródłem prawdy.

Ustawienia w `.env`:

| zmienna | domyślnie | opis |
|---|---|---|
| `JUDGE_API_KEY` | – | z `JUDGE_VERTEX_PROJECT`: klucz API z Google Cloud (konfiguracja niżej); bez niego: klucz z [AI Studio](https://aistudio.google.com/apikey) |
| `JUDGE_VERTEX_PROJECT` | – | ID projektu Google Cloud – sędzia przez Vertex AI, rozliczany przez konto rozliczeniowe projektu (środki z przedmiotu); puste = Gemini API z AI Studio, które dla nowych kont wymaga kupienia kredytów AI Studio (prepay) |
| `JUDGE_VERTEX_LOCATION` | `global` | region Vertex AI |
| `JUDGE_MODEL` | `gemini-3.5-flash-lite` | model sędziego |
| `JUDGE_THINKING_LEVEL` | `minimal` | `minimal` / `low` / `medium` / `high` |
| `JUDGE_SEED` | `0` | seed sędziego (nadpisuje go `--seed`) |

Konfiguracja Vertex AI (w konsoli Google Cloud Vertex AI występuje teraz jako „Agent Platform”,
usługa `aiplatform.googleapis.com`):

1. Projekt podpięty do konta rozliczeniowego ze środkami z przedmiotu (zwykle podpina się sam
   przy tworzeniu projektu).
2. Włączone [Agent Platform API](https://console.cloud.google.com/apis/library/aiplatform.googleapis.com).
3. Konto usługi z rolą **Agent Platform User** (`roles/aiplatform.user`) nadaną na poziomie
   projektu w [IAM](https://console.cloud.google.com/iam-admin/iam) („Przyznaj dostęp”) – nie
   w zakładce uprawnień samego konta usługi. Bez tej roli każde wywołanie kończy się
   `403 PERMISSION_DENIED` (`aiplatform.endpoints.predict`).
4. [Klucz API](https://console.cloud.google.com/apis/credentials) („Utwórz dane logowania” →
   „Klucz interfejsu API”) powiązany z tym kontem usługi i ograniczony do Agent Platform API →
   `JUDGE_API_KEY`.
5. ID projektu (strona główna konsoli, „Project info”; nie numer projektu) →
   `JUDGE_VERTEX_PROJECT`.

Koszty widać z opóźnieniem do doby w [Billing](https://console.cloud.google.com/billing) →
konto → „Raporty” (grupowanie po usłudze): przy pokryciu ze środków „Suma częściowa” wynosi $0.

## Etap 1: system bazowy

### Temat i dane

System pomaga uczyć się z dostarczonych materiałów: student zadaje pytanie po angielsku,
a aplikacja odpowiada na podstawie fragmentów materiałów i wskazuje je jako źródła (`[n]`).
Gdy materiały nie zawierają odpowiedzi, odmawia zamiast zgadywać. Przykładowe materiały to
notatki z 9 wykładów Missing Semester 2026 (Markdown) i slajdy z 12 wykładów MIT 6.0001 (PDF) –
dwa różne formaty i dwa różne style tekstu (ciągła proza vs krótkie punkty na slajdach)
([Dane](#dane)). Projekt nie używa fine-tuningu – modelem bazowym jest
`qwen3.5:4b` z promptem.

### Zadanie agenta w E3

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

### Działający start

Pytanie przechodzi przez cały system zgodnie z [Uruchomieniem](#uruchomienie):
`make check` → `make ingest` (materiały z `data/raw/`, bez próbek startera) → `make ask`.
Zmiany względem startera potrzebne do własnych danych:
- `scripts/fetch_corpus.py` pobiera materiały do `DATA_DIR` (wersja Missing Semester przypięta
  do commita, żeby korpus był powtarzalny),
- ingest obsługuje kilka korpusów w podkatalogach `DATA_DIR`, a `source_ids` zawierają ścieżkę
  względem niego (`mit-6-0001/MIT6_0001F16_Lec1.pdf#p3`); Markdown parsuje biblioteka, a powtórzone
  nagłówki dostają numer (`#Debugging (2)`), żeby źródła były jednoznaczne,
- prompty i komunikaty, które widzi model, są po angielsku – tak jak materiały i pytania,
- `scripts/show_blocks.py` pokazuje wynik parsowania przed chunkingiem (bez Ollamy i Qdranta).

### Przykłady testowe

110 pytań w `eval/golden.jsonl`: 80 łatwych, 20 wymagających dwóch fragmentów i 10 spoza
materiałów ([Zbiór testowy](#zbiór-testowy)). Każde ma oczekiwaną odpowiedź i oczekiwane źródła
(`source_ids`). Pytania powstały przed pierwszym uruchomieniem systemu na tych materiałach,
pisane własnymi słowami, a nie zdaniami z materiałów. Po pomiarze poprawiliśmy tylko usterki
w samym zestawie (ucięte pytania i odpowiedzi, literówki, błędny termin w pytaniu), a nie
oczekiwane wyniki pod odpowiedzi systemu.

### Pomiar bazowy

Przebieg zapisany w [`eval/runs/e1/first_version/`](eval/runs/e1/first_version/README.md) (wyniki, ustawienia
w polu `config`, ręczne oceny i środowisko). Konfiguracja: `qwen3.5:4b`, embedding
`qwen3-embedding:0.6b`, chunking `recursive` (600 znaków, overlap 100), `TOP_K=4`, temperature 0.
`TOP_K=4` i `CHUNK_SIZE=600` to zalecenia startera dla laptopa z 8 GB RAM i `qwen3.5:4b` (profil S
w [wymaganiach sprzętowych](README.starter.md#wymagania-sprzętowe)).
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

## Etap 2: poprawa jakości

### Automatyczna ocena odpowiedzi (LLM-as-a-judge)

Ręczna ocena 110 odpowiedzi przy każdym przebiegu E2 i E3 jest za droga, więc ocenę przejmuje
sędzia – LLM z tymi samymi ocenami co ocena ręczna (`poprawna` / `błędna` / `poprawna_odmowa`).
Przed dalszym użyciem sprawdziliśmy go na przebiegu bazowym, dla którego mamy oceny ludzkie. Jak
działa i jak go uruchomić: [LLM-as-a-judge](#llm-as-a-judge).

Wybory:
- **model** `gemini-3.5-flash-lite` przez Vertex AI – najnowszy tani model, rozliczany
  ze środków Google Cloud z przedmiotu (Gemini API z AI Studio wymagało dokupienia własnych
  kredytów),
- **natywne API** (`google-genai`), bo tylko tam `seed` jest udokumentowanym parametrem; od 3.5
  Flash-Lite `temperature` jest ignorowana, a thinkingu nie da się wyłączyć, więc sędzia używa
  najniższego poziomu (`minimal`) i stałego `seed`,
- **wejście**: pytanie, odpowiedź wzorcowa i odpowiedź systemu (bez fragmentów kontekstu) –
  pytanie wyznacza, czego wymagamy, a wzorzec, co jest prawdą; pytania spoza materiałów mają
  osobny prompt, który sprawdza tylko, czy system odmówił,
- **uzasadnienie** (pisane przez sędziego LLM) – jedno, dwa zdania przed decyzją, zapisywane w `note`.

Kalibracja na E1 (pliki `*.judge-seed{0,1,2}.jsonl` w
[`eval/runs/e1/first_version/`](eval/runs/e1/first_version/README.md)):

| | pytań | zgodne z oceną ręczną |
|---|---|---|
| **wszystkie** | 110 | 108 (98%) |
| easy | 80 | 79 |
| multi | 20 | 19 |
| out_of_scope | 10 | 10 |
| Missing Semester | 50 | 49 |
| MIT 6.0001 | 50 | 49 |

- **Powtarzalność**: trzy przebiegi z `seed` 0, 1 i 2 dały identyczne oceny wszystkich 110
  odpowiedzi, więc kolejne przebiegi oceniamy raz (`--seed 0`).
- **Koszt**: dla jednego przebiegu ewaluacji ok. 48,6 tys. tokenów wejścia i 4,4 tys. tokenów wyjścia; API nie
  zgłosiło tokenów thinkingu.

Obie niezgodności to przypadki graniczne:
- `missing-semester/shipping-code.md:multi-1` (człowiek `poprawna`, sędzia `błędna`) – odpowiedź
  podaje wymaganą treść (dla bibliotek zakresy wersji, „to maximize compatibility with the wider
  ecosystem”), ale poprzedza ją zastrzeżeniem, że kontekst nie mówi tego wprost; sędzia uznał to
  za pominięcie części pytania,
- `mit-6-0001/MIT6_0001F16_Lec12.pdf:easy-2` (człowiek `błędna`, sędzia `poprawna`) – odpowiedź
  niejednoznaczna: „and” łączy dwa przypadki (lista już posortowana; sortowanie przed
  wyszukiwaniem, które się nie opłaca), więc czytana dosłownie przeczy wzorcowi, a czytana jako
  dwa przypadki – zgadza się z nim.

Finalna decyzja dla E2 i E3:
- ocena sędziego LLM jest na tyle zgodna z oceną człowieka, że ją zastąpi w dalszych eksperymentach,
- ocena sędziego LLM nie zmienia się między kolejnymi przebiegami, więc każdy zestaw odpowiedzi
  ocenimy jednym przebiegiem sędziego (bez głosowania większościowego).

### Poprawki

Kolejne zmiany wybieramy na podstawie analizy błędów retrievalu z E1
([`eval/runs/e1/first_version/retrieval_misses.md`](eval/runs/e1/first_version/retrieval_misses.md)). Każdą
mierzymy osobno na złotym zestawie, na tych samych ustawieniach co E1 (`CHUNK_SIZE=600`,
`CHUNK_OVERLAP=100`, `TOP_K=4`), i decydujemy, czy ją zostawiamy. Poprawki retrievalu mierzymy
samym `make eval` (bez generacji odpowiedzi); odpowiedzi z sędzią ocenimy dla zestawu przyjętych
poprawek.

| poprawka | recall@1 | recall@3 | recall@5 | MRR | kontekst [znaki] | retrieval [s] | decyzja |
|---|---|---|---|---|---|---|---|
| E1 (punkt odniesienia) | 0.665 | 0.820 | 0.890 | 0.821 | 1436 | – | – |
| [usunięcie powtarzających się chunków](#usunięcie-powtarzających-się-chunków) | 0.665 | 0.845 | 0.900 | 0.831 | 1466 | 0.06 | stosujemy |
| [wyszukiwanie hybrydowe (embeddingi + BM25)](#wyszukiwanie-hybrydowe-embeddingi--bm25) | 0.690 | 0.870 | 0.915 | 0.843 | 1559 | 0.06 | stosujemy |
| [reranking cross-encoderem](#reranking-cross-encoderem) | 0.760 | 0.930 | 0.950 | 0.907 | 1639 | 6.9 | stosujemy |
| [naprawa ligatur w PDF-ach](#naprawa-ligatur-w-pdf-ach) | 0.770 | 0.920 | 0.950 | 0.913 | 1640 | 5.9 | stosujemy |

Wiersze z poprawkami są kumulatywne: każda kolejna jest mierzona razem z poprzednimi przyjętymi.

Ustawienia w `.env` (domyślnie konfiguracja końcowa E2; E1 to `RETRIEVAL=dense`, puste
`RERANK_MODEL`, `FIX_PDF_LIGATURES=false`). Po zmianie `FIX_PDF_LIGATURES` albo na kolekcji sprzed
E2: `make ingest ARGS=--recreate`.

| zmienna | domyślnie | opis |
|---|---|---|
| `RETRIEVAL` | `hybrid` | `dense` (embeddingi), `bm25` albo `hybrid` (oba) |
| `RETRIEVAL_CANDIDATES` | `20` | kandydaci z każdej metody przed fuzją i rerankingiem |
| `RERANK_MODEL` | `BAAI/bge-reranker-v2-m3-int8` | cross-encoder (FastEmbed, CPU); puste = bez rerankingu |
| `FIX_PDF_LIGATURES` | `true` | naprawa ligatur w PDF-ach |

#### Usunięcie powtarzających się chunków

Część miejsc w kontekście zajmowały chunki bez nowej treści: strona licencyjna OCW, identyczna
w każdym z 12 PDF-ów (przy `Lec1.pdf:easy-1` całe top 5 to jej kopie), i krótkie chunki – np. sam
nagłówek – powtórzone w całości w overlapie następnego (błąd sklejania w chunkingu `recursive`).
Teraz identyczny blok zostaje tylko raz, a krótki kawałek dokleja się do następnego. Żaden tekst
nie znika z indeksu (985 → 969 chunków).

Wynik ([`eval/runs/e2/chunk_cleanup/`](eval/runs/e2/chunk_cleanup/README.md)): 5 pytań lepiej, żadne gorzej.
**Stosujemy.**

#### Wyszukiwanie hybrydowe (embeddingi + BM25)

Embedding gubi dokładne słowa – rzadkie nazwy, komendy i flagi; np. przy pytaniu o przykład
z projektorem (`Lec4.pdf:multi-1`) żaden z oczekiwanych slajdów nie trafił do top 5. Dodaliśmy
BM25 jako wektor sparse w Qdrancie (`bm25.py`, bez dodatkowego modelu); obie metody zwracają po
20 kandydatów, a listy łączy fuzja RRF.

Wynik ([`eval/runs/e2/hybrid/`](eval/runs/e2/hybrid/README.md)): 19 pytań lepiej, 12 gorzej. W średnich niewiele
(MRR +0.012), ale pytania `multi` wyraźnie zyskują (recall@5 0.600 → 0.725), a pytanie
z projektorem ma oba slajdy na pozycjach 1 i 2. Pogorszenia to szum BM25 bez stemmingu („exceptions”
nie pasuje do „exception”); sam BM25 jest gorszy od embeddingów, więc tylko w połączeniu.
**Stosujemy** – tani i pomaga pytaniom `multi`.

#### Reranking cross-encoderem

Embedding koduje pytanie i chunk osobno, więc właściwy chunk bywa wśród kandydatów, ale nisko.
Cross-encoder (`BAAI/bge-reranker-v2-m3-int8`, ~0,6 GB, na CPU) czyta pytanie razem z każdym
z 20 kandydatów i ustala nową kolejność.

Wynik ([`eval/runs/e2/rerank/`](eval/runs/e2/rerank/README.md)): największy zysk w E2 – 23 pytania lepiej,
10 gorzej, recall@1 0.690 → 0.760, MRR 0.843 → 0.907; znikają też prawie wszystkie pogorszenia
z BM25. Reranking bez BM25 daje w średnich prawie to samo, ale z BM25 pytania `multi` wypadają
lepiej (recall@5 0.725 → 0.800). Koszt: ok. 7 s retrievalu na pytanie. **Stosujemy.**

#### Naprawa ligatur w PDF-ach

W 4 PDF-ach MIT 6.0001 ligatury „ti” i „ft” wyciągają się jako pojedyncze znaki (`operaAons`,
`exponen;al`, `a_er`). Błąd jest w samych plikach (tabela znaków fontu), więc inny parser nie
pomoże. Dla każdego PDF-a ustalamy, który znak zastępuje ligaturę (słowo po zamianie musi być
w słowniku korpusu), i naprawiamy tekst przed chunkingiem: 282 zamiany, bez fałszywych (podgląd:
`uv run python scripts/show_blocks.py --ligatures`). `source_ids` się nie zmieniają.

Wynik ([`eval/runs/e2/ligatures/`](eval/runs/e2/ligatures/README.md)): 2 pytania lepiej, 2 gorzej – przy
rerankingu właściwe chunki były wysoko już z zepsutymi słowami. **Stosujemy**, bo model dostaje
w kontekście czysty tekst.

### Porównanie z E1

Końcowa konfiguracja E2 to E1 z czterema poprawkami powyżej; model, embedding, prompt i chunking
są bez zmian. Przebieg z generacją i oceną sędziego:
[`eval/runs/e2/after_second_stage/`](eval/runs/e2/after_second_stage/README.md).

Metryki automatyczne (E1 → E2):

| | pytań | recall@1 | recall@5 | MRR | refusal_ok | citation_hit | inline_cited | kontekst [znaki] | czas [s] |
|---|---|---|---|---|---|---|---|---|---|
| **wszystkie** | 110 | 0.67 → 0.77 | 0.89 → 0.95 | 0.82 → 0.91 | 0.94 → 1.00 | 0.87 → 0.95 | 0.65 → 0.70 | 1436 → 1640 | 3.04 → 11.00 |
| easy | 80 | 0.74 → 0.86 | 0.96 → 0.99 | 0.83 → 0.92 | 0.96 → 1.00 | 0.89 → 0.97 | 0.61 → 0.66 | 1466 → 1619 | 3.14 → 10.91 |
| multi | 20 | 0.38 → 0.40 | 0.60 → 0.80 | 0.79 → 0.89 | 0.90 → 1.00 | 0.80 → 0.85 | 0.80 → 0.85 | 1296 → 1679 | 3.23 → 12.22 |
| out_of_scope | 10 | – | – | – | 0.80 → 1.00 | – | – | 1478 → 1732 | 1.83 → 9.25 |
| Missing Semester | 50 | 0.77 → 0.85 | 0.94 → 0.98 | 0.89 → 0.95 | 0.96 → 1.00 | 0.92 → 0.98 | 0.72 → 0.78 | 1650 → 1828 | 2.99 → 11.72 |
| MIT 6.0001 | 50 | 0.56 → 0.69 | 0.84 → 0.92 | 0.75 → 0.87 | 0.94 → 1.00 | 0.82 → 0.92 | 0.58 → 0.62 | 1214 → 1435 | 3.33 → 10.63 |

Poprawność według sędziego (E1 → E2; dla E1 też ocena sędziego, nie ręczna):

| | pytań | poprawna | błędna | poprawna odmowa |
|---|---|---|---|---|
| **wszystkie** | 110 | 81 (74%) → 88 (80%) | 19 (17%) → 12 (11%) | 10 (9%) → 10 (9%) |
| easy | 80 | 73 (91%) → 75 (94%) | 7 (9%) → 5 (6%) | – |
| multi | 20 | 8 (40%) → 13 (65%) | 12 (60%) → 7 (35%) | – |
| out_of_scope | 10 | – | – | 10 (100%) → 10 (100%) |
| Missing Semester | 50 | 41 (82%) → 46 (92%) | 9 (18%) → 4 (8%) | – |
| MIT 6.0001 | 50 | 40 (80%) → 42 (84%) | 10 (20%) → 8 (16%) | – |

12 pytań się poprawiło (w 8 z nich model dostał więcej oczekiwanych źródeł), 5 pogorszyło –
wszystkie z MIT 6.0001 i wszystkie z oczekiwanym slajdem na pozycji [1], więc to błędy
generacji (niepotrzebna odmowa, urwana odpowiedź, odpowiedź obok pytania).

Wnioski:
- **pytania `multi`**: 40% → 65% poprawnych, głównie dlatego, że retrieval częściej daje oba
  fragmenty (recall@5 0.60 → 0.80),
- **odmowy i cytowania**: `refusal_ok` 1.00, `citation_hit` 0.95; znaczniki `[n]` w tekście ma
  wciąż tylko 70% odpowiedzi – to sprawa promptu, którego nie zmienialiśmy,
- **koszt**: odpowiedź trwa 11 s zamiast 3 s, głównie przez reranking na CPU,
- **pozostałe błędy** (12): w każdym model widział co najmniej połowę oczekiwanych źródeł, więc
  to głównie błędy generacji (pominięta część pytania, sprzeczność z materiałem, odmowa, urwana
  odpowiedź). W E3 agent może doczytać brakujący fragment albo osobno wyszukać drugą część
  pytania `multi`.

## Etap 3: agent z tool callingiem

### Poprawka przed agentem: ucięte odpowiedzi

Kilka odpowiedzi urywało się w pół zdania na cudzysłowie przepisanym ze źródła: przy structured
output `native` model wpisywał `"` bez escapowania, co kończyło pole `answer`. Dodaliśmy do
promptu regułę, żeby zapisywać go jako `\"`. Wynik ([`eval/runs/e3/quote_fix/`](eval/runs/e3/quote_fix/README.md)):
żadna odpowiedź nie jest ucięta, sędzia 88 → 89 poprawnych. Ten przebieg jest punktem
odniesienia dla agenta.

### Agent

Agent (`make agent`, `make eval ARGS=--agent`) zaczyna od tego samego retrievalu co RAG, a potem
model sam decyduje, czy dobrać fragmenty: `search_docs(query)` wyszukuje osobno część pytania,
której kontekst nie pokrywa, a `read_next(n)` doczytuje chunk następujący po fragmencie [n]
(dalszy ciąg sekcji albo następny slajd). Odpowiedź końcową pisze ten sam prompt co w RAG, ze
wszystkimi zebranymi fragmentami. Pomiar przy limitach: 2 rundy narzędzi, do 10 fragmentów,
3 fragmenty na dodatkowe wyszukiwanie ([`eval/runs/e3/agent/`](eval/runs/e3/agent/README.md)):

| | RAG | agent |
|---|---|---|
| sędzia: poprawna / błędna / poprawna_odmowa | 89 / 11 / 10 | 94 / 6 / 10 |
| pytania `multi` poprawne | 14 / 20 | 18 / 20 |
| latencja odpowiedzi | 12.0 s | 15.6 s |

Agent naprawia część pytań złożonych i takich, w których odpowiedź jest w następnym chunku. Jedną
odpowiedź pogorszył (wyszukiwanie znalazło slajd z tematami całego kursu zamiast wykładu), a część
pozostałych zmian to szum modelu i sędziego. Model woła narzędzie prawie przy każdym pytaniu,
także przy łatwych i spoza materiałów, stąd dłuższy czas odpowiedzi.

### Próba: zmieniony prompt odpowiedzi (odrzucona)

Część błędów to generacja: odpowiedź jest w kontekście, a model pisze, że materiały jej nie
podają, albo dokłada własne rozumowanie. Sprawdziliśmy prompt, który każe zaczynać od
bezpośredniej odpowiedzi i odmawiać tylko wtedy, gdy żaden fragment nie dotyczy pytania
([`eval/runs/e3/answer_prompt/`](eval/runs/e3/answer_prompt/README.md)). Sędzia: RAG 89 → 89 poprawnych, agent
94 → 93. Prompt naprawia błędy, dla których powstał, ale skraca inne odpowiedzi tak, że gubią
sedno, więc zostaliśmy przy poprzednim prompcie.

### Agent, który sam szuka (`AGENT_MODE=autonomous`)

Drugi wariant agenta realizuje plan narzędzi z [Zadania agenta w E3](#zadanie-agenta-w-e3): nie ma
startowego retrievalu – model dostaje samo pytanie i sam decyduje, czego i gdzie szukać. Odpowiedź
końcowa powstaje tak samo jak w RAG i w agencie z retrievalem startowym (ten sam prompt), ze
wszystkimi zebranymi fragmentami; gdy agent nic nie znajdzie, dostaje pusty kontekst i odmawia.

| narzędzie | co robi |
|---|---|
| `search_docs(query, k?, sources?)` | retrieval jak w RAG (hybrid + reranking); `sources` – pliki albo kurs z `list_sources` (filtr po polu `source`) |
| `keyword_search(query, sources?)` | samo BM25 – dokładne słowa (komendy, flagi, nazwy funkcji) |
| `read_source(n)` | cała sekcja Markdowna / strona PDF, z której pochodzi fragment [n] (do 2500 znaków) |
| `list_sources(course?)` | kursy i pliki z tytułami wykładów |

Względem planu: filtr kursu / wykładu to lista plików z `list_sources` (bez nowego pola w payloadzie
i ponownego ingestu), a `read_source` przyjmuje numer fragmentu zamiast `source_id`, żeby model nie
przepisywał identyfikatorów. Recall agenta to `context_recall` – część oczekiwanych źródeł wśród
zebranych fragmentów (recall@k i MRR w wynikach dotyczą retrievalu RAG, którego ten agent nie widzi).

```bash
# w .env: AGENT_MODE=autonomous
make agent Q="..."
make eval ARGS=--agent      # wyniki z dopiskiem _agent-autonomous
```

Ustawienia agenta (w `.env`):

| zmienna | domyślnie | opis |
|---|---|---|
| `AGENT_MODE` | `assisted` | `assisted` – startowy retrieval jak w RAG + `search_docs` / `read_next`; `autonomous` – bez niego, narzędzia z tabeli wyżej |
| `AGENT_MAX_ROUNDS` | `2` | rundy pętli narzędzi w trybie `assisted` |
| `AGENT_AUTONOMOUS_MAX_ROUNDS` | `4` | rundy pętli narzędzi w trybie `autonomous` |
| `AGENT_MAX_FRAGMENTS` | `10` | różnych fragmentów na pytanie (okno kontekstu); ≥ `TOP_K` |
| `AGENT_SEARCH_K` | `3` | fragmentów na dodatkowe `search_docs` w trybie `assisted` |
| `AGENT_LOOP_MAX_TOKENS` | `128` | limit tokenów odpowiedzi modelu w pętli (odpowiedź końcowa bez limitu) |

## Starter

Projekt jest forkiem startera RAG `idm-rag-starter` przygotowanego przez prowadzącego kurs.
Oryginalny README startera: [README.starter.md](README.starter.md).
