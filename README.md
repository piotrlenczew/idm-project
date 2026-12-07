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
w `eval/` (np. `eval/first_version/`) z krótkim `README.md` opisującym przebieg i środowisko.

Poprawność odpowiedzi oceniają ludzie, porównując odpowiedź modelu z oczekiwaną:
`poprawna` / `błędna` / `poprawna_odmowa` (odmowa na pytanie spoza materiałów; odmowa na pytanie,
na które materiały odpowiadają, jest `błędna`). Skrypt pokazuje pytanie, oczekiwaną odpowiedź,
odpowiedź modelu i tekst cytowanych fragmentów:

```bash
uv run python scripts/grade_answers.py eval/first_version/<wyniki>.json
```

Oceny trafiają od razu do pliku obok wyników (`<wyniki>.grades.jsonl`, linia
`{"id", "grade", "note"}`), a kolejne uruchomienie pokazuje tylko pytania jeszcze nieocenione. `--summary` zlicza oceny łącznie i dla każdego tagu.

### LLM-as-a-judge

W kolejnych etapach odpowiedzi ocenia automatycznie sędzia – Gemini przez natywne API
(`google-genai`), z tymi samymi ocenami co ocena ręczna:

```bash
make judge ARGS="eval/first_version/<wyniki>.json --seed 0"   # uv run rag judge <wyniki>.json --seed 0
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

Przebieg zapisany w [`eval/first_version/`](eval/first_version/README.md) (wyniki, ustawienia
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
[`eval/first_version/`](eval/first_version/README.md)):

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
([`eval/first_version/retrieval_misses.md`](eval/first_version/retrieval_misses.md)). Każdą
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

Ustawienia dodane w E2 (w `.env`). Wartości domyślne to konfiguracja końcowa E2:

| zmienna | domyślnie | opis |
|---|---|---|
| `RETRIEVAL` | `hybrid` | `dense` – embeddingi; `bm25` – wyszukiwanie leksykalne (`rag/bm25.py`); `hybrid` – obie listy połączone fuzją RRF (k = 60) |
| `RETRIEVAL_CANDIDATES` | `20` | ilu kandydatów pobiera każda metoda przed fuzją (`hybrid`) i rerankingiem |
| `RERANK_MODEL` | `BAAI/bge-reranker-v2-m3-int8` | cross-encoder z FastEmbed (CPU, ONNX); puste = bez rerankingu. Pierwsze użycie pobiera model do `.cache/fastembed/` |
| `FIX_PDF_LIGATURES` | `true` | naprawa zepsutych ligatur w PDF-ach (`operaAons` → `operations`); zmienia tekst bloków, więc po przełączeniu `make ingest ARGS=--recreate`. Podgląd zamian: `uv run python scripts/show_blocks.py --ligatures` |

Kolekcja musi mieć wektor sparse `bm25` – kolekcję sprzed tej zmiany trzeba zbudować od nowa
(`make ingest ARGS=--recreate`).

#### Usunięcie powtarzających się chunków

Problem: w E1 część miejsc w top-k zajmowały chunki, które nie wnoszą nic nowego:
- **ten sam blok słowo w słowo** – strona licencyjna MIT OpenCourseWare jest ostatnią stroną
  każdego z 12 PDF-ów; przy pytaniach z nazwą kursu kilka jej kopii wypychało właściwe slajdy
  (przy `mit-6-0001/MIT6_0001F16_Lec1.pdf:easy-1` całe top 5 to kopie tej strony, recall@5 = 0;
  po zmianie zostaje jedna, a właściwe slajdy są na pozycjach 2 i 5),
- **chunk w całości zawarty w następnym** – błąd sklejania w chunkingu `recursive`: gdy po
  krótkim kawałku (np. samym nagłówku `## The shell language (bash)`) szedł długi akapit, krótki
  kawałek stawał się osobnym chunkiem, a potem jako overlap trafiał jeszcze raz na początek
  następnego. Taki 28-znakowy chunk z samym nagłówkiem ma embedding bliski każdemu pytaniu
  na dany temat.

Zmiana (`chunking.py`):
- `_merge` nie zamyka chunka, który w całości zmieściłby się w overlapie – dokleja do niego
  następny kawałek. Górna granica długości chunka się nie zmienia (`size` + `overlap` +
  separator, tak jak wcześniej),
- `drop_duplicate_blocks` (wywoływana w `ingest.build_chunks`) pomija blok – stronę PDF albo
  sekcję Markdowna – którego cały tekst jest identyczny z wcześniejszym blokiem (zostaje pierwsza
  kopia). Pomija zawsze cały blok, nigdy jego część.

Żaden tekst nie znika z indeksu: każdy usunięty chunk jest w całości zawarty w innym. Fragmenty referencyjne (`source_ids`) się nie zmieniają, gdyż nie ma wśród nich usuniętych fragmentów. Korpus: 985 → 969 chunków.

Wynik ([`eval/chunk_cleanup/`](eval/chunk_cleanup/README.md)): zmieniło się 5 pytań, wszystkie
na lepsze, żadne na gorsze:

| pytanie | recall@3 | recall@5 | MRR |
|---|---|---|---|
| `mit-6-0001/MIT6_0001F16_Lec1.pdf:easy-1` | 0 → 1 | 0 → 1 | 0 → 0.5 |
| `missing-semester/course-shell.md:easy-4` | 0 → 1 | 1 | 0.25 → 0.33 |
| `missing-semester/command-line-environment.md:multi-1` | 0 → 0.5 | 0.5 | 0.25 → 0.33 |
| `missing-semester/course-shell.md:easy-3` | 1 | 1 | 0.33 → 0.5 |
| `missing-semester/command-line-environment.md:multi-2` | 0.5 | 0.5 | 0.33 → 0.5 |

Recall@1 się nie zmienił – usunięte chunki stały zwykle na pozycjach 2–4, więc właściwe fragmenty
przesunęły się w obrębie top 3, a nie na pierwsze miejsce. Kontekst wydłużył się o 30 znaków,
bo krótkie chunki zastąpiły pełne fragmenty.

Decyzja: **stosujemy** – zysk jest mały, ale bez żadnego pogorszenia i bez utraty tekstu.

#### Wyszukiwanie hybrydowe (embeddingi + BM25)

Problem: embedding gubi dokładne słowa – rzadkie nazwy, komendy i flagi rozmywają się
w wektorze „znaczenia”. Przykładem może być pytanie z projektorem
`mit-6-0001/MIT6_0001F16_Lec4.pdf:multi-1`, gdzie żaden z dwóch
oczekiwanych slajdów nie trafił do top 5.

Zmiana (`bm25.py`, `retrieve.py`, `store.py`, `RETRIEVAL=hybrid`):
- **BM25** (bag of words) jako wektor sparse `bm25` w Qdrancie obok wektora `dense`. Tokenizacja
  jest prosta: małe litery, ciągi liter, cyfr i `_` (`-fsanitize=thread` → `fsanitize`, `thread`),
  bez stemmingu i stop words. W chunku zapisujemy część wzoru BM25 zależną od liczby wystąpień
  słowa i długości chunka (k1 = 1.2, b = 0.75), a IDF dolicza Qdrant z całej kolekcji – dzięki temu
  nie potrzeba zewnętrznego modelu ani pobierania plików,
- **fuzja RRF**: obie metody zwracają po 20 kandydatów, chunk dostaje 1 / (60 + pozycja) z każdej
  listy, na której jest. Listy łączymy po pozycjach, a nie po wynikach, bo cosine similarity
  i wynik BM25 mają nieporównywalne skale.

Wynik ([`eval/hybrid/`](eval/hybrid/README.md)), względem poprzedniego stanu:
19 pytań lepiej, 12 gorzej. Zysk jest mały w średnich (MRR +0.012), ale wyraźny dla pytań
`multi`: recall@5 0.600 → 0.725, recall@3 0.475 → 0.650. Przypadek „exact” z projektorem
(`Lec4.pdf:multi-1`) przechodzi z recall@5 = 0 na oba slajdy na pozycjach 1 i 2.

Pogorszenia (np. `Lec7.pdf:easy-1` „How to catch different exceptions separately?”: właściwy
slajd z [1] wypada poza top 5) biorą się z szumu BM25: bez stemmingu „exceptions” nie pasuje do
„exception”, a częste słowa pytania („how”, „to”) dają punkty przypadkowym chunkom. Sam BM25 (bez
embeddingów, przebieg dodatkowy) jest wyraźnie gorszy od embeddingów na MIT 6.0001 (recall@5
0.86 → 0.67, m.in. przez zepsute ligatury w PDF-ach), a na Missing Semester wypada podobnie –
dlatego tylko w połączeniu.

Decyzja: **stosujemy** – poprawia pytania `multi`, najsłabszy punkt E1, kosztuje ułamek sekundy
na pytanie i nie wymaga dodatkowego modelu. Ten sam indeks BM25 przyda się w E3 jako narzędzie
`keyword_search`.

#### Reranking cross-encoderem

Problem: embedding koduje pytanie i chunk osobno, więc kolejność kandydatów bywa zła. Nie jest on w stanie uwzględnić relacji między chunkami, więc przykładowo dwa pytania o to samo mogą być bardziej podobne niż odpowiedź na pytanie.

Zmiana (`rerank.py`, `RERANK_MODEL`): cross-encoder czyta pytanie razem z każdym z 20 kandydatów
(`RETRIEVAL_CANDIDATES`) i ustala nową kolejność; do kontekstu trafia top-k. Model
`BAAI/bge-reranker-v2-m3-int8` (568M parametrów, wersja int8, ~0,6 GB) działa lokalnie na CPU
przez FastEmbed (ONNX Runtime) – Ollama nie ma endpointu do rerankingu. Przy pierwszym użyciu
model pobiera się do `.cache/fastembed/`.

Wynik ([`eval/rerank/`](eval/rerank/README.md)), kumulatywnie na wyszukiwaniu hybrydowym:
23 pytania lepiej, 10 gorzej. To największy zysk w E2: recall@1 0.690 → 0.760, recall@3
0.870 → 0.930, MRR 0.843 → 0.907; dla MIT 6.0001 recall@1 0.60 → 0.67, dla pytań `multi`
recall@5 0.725 → 0.800. Reranking usuwa też większość pogorszeń z BM25 (`Lec7.pdf:easy-1`,
`Lec3.pdf:easy-1`, `Lec10.pdf:easy-3` wracają na pozycję 1).

Wariant dodatkowy – reranking bez BM25 (`RETRIEVAL=dense`): recall@1 0.755, recall@3 0.920,
recall@5 0.935, MRR 0.904. Przy rerankingu BM25 wnosi już niewiele w średnich (recall@1–5
+0.005–0.015, czyli 1–2 pytania), ale nadal pomaga pytaniom `multi` (recall@3
0.700 → 0.750, recall@5 0.725 → 0.800).

Koszt: ~7 s retrievalu na pytanie (8 rdzeni CPU w WSL2) zamiast poniżej 0,1 s – tyle samo
dłużej trwa każde `make ask`.

Decyzja: **stosujemy** – największa poprawa jakości retrievalu w E2; czas odpowiedzi zmierzymy
w przebiegu z generacją.

#### Naprawa ligatur w PDF-ach

Problem: w 4 z 12 PDF-ów MIT 6.0001 (`Lec6`, `Lec10`, `Lec11`, `Lec12`) ligatury „ti” i „ft”
wyciągają się jako pojedyncze znaki: `operaAons`, `exponen;al`, `dicSonary`, `a_er`. Błąd jest
w samych plikach – tabela ToUnicode fontu (PDF-y zapisane z PowerPointa przez Quartz na macOS)
opisuje glif ligatury jako zwykły znak, np. w `Lec10` font Calibri-Light mapuje go na „A”. Każda
biblioteka czytająca PDF dostaje ten sam tekst, więc zmiana parsera nie pomoże. Zepsute są
właśnie słowa kluczowe wykładów o złożoności i rekurencji (function, iteration, exponential,
induction), a w analizie błędów E1 ligatury były czynnikiem w 5 przypadkach (16, 18, 21, 23, 28).

Zmiana (`normalize.py`, `ingest.load_corpus`, `FIX_PDF_LIGATURES=true`) – naprawa tekstu przed
chunkingiem:
- **mapowanie per plik**: znak zastępczy zależy od fontu (`A`, `S`, `;`, `!`, `E`, `_`), więc dla
  każdego PDF-a sprawdzamy, która ligatura zamienia słowo z nietypowym znakiem w słowo ze
  słownika całego korpusu (Markdown i PDF-y; słowo zepsute w jednym wykładzie bywa poprawne
  w innym). Mapowanie przyjmujemy przy co najmniej 3 takich słowach,
- **zamiana słowa**, gdy wynik jest w słowniku (`operaAons` → `operations`, `a_er` → `after`) albo
  gdy znak stoi między małymi literami i nie jest `_` ani `!` (`memoizaAon` → `memoization`,
  słowo spoza słownika). Słowa z innymi wielkimi literami (camelCase), identyfikatory
  (`merge_sort`, `bisect_`) i interpunkcja (`break!`) zostają bez zmian.

Wyuczone mapowania: `Lec6` `S` → ti; `Lec10` `A`, `!` → ti; `Lec11` `;` → ti; `Lec12` `A`, `E` →
ti, `_` → ft. Razem 282 zamiany w 109 z 969 chunków; przejrzeliśmy całą listę
(`uv run python scripts/show_blocks.py --ligatures`) i nie ma w niej fałszywych zamian. Zostają
pojedyncze słowa ze znakiem na początku, których nie ma w słowniku (np. `!mer` – „timer”).
Podział na bloki i `source_ids` się nie zmieniają, więc złoty zestaw zostaje bez zmian. Zmienia
się tekst bloków, dlatego naprawa jest za flagą: przebiegi zrobione bez niej (E1 i wcześniejsze
poprawki) zachowują poprawne `start`/`length`, a `scripts/grade_answers.py` bierze flagę z pola `config`
pliku wyników.

Wynik ([`eval/ligatures/`](eval/ligatures/README.md)), kumulatywnie na rerankingu: zmieniły się
4 pytania, wszystkie z MIT 6.0001 – 2 lepiej (`Lec11.pdf:easy-1` trafia na pozycję 1,
`Lec7.pdf:easy-3` MRR 0.33 → 0.50), 2 gorzej (`Lec10.pdf:multi-1` i `Lec12.pdf:multi-1` tracą
drugi oczekiwany slajd z top 3, ale nie z top 5). W średnich to szum (recall@1 +0.01, recall@3
−0.01, MRR +0.006) – przy rerankingu właściwe chunki trafiały na czołowe pozycje już
z zepsutymi słowami.

Decyzja: **stosujemy** – nie zmienia jakości retrievalu, a model dostaje w kontekście czysty
tekst („operations” zamiast „operaAons”), który cytuje w odpowiedzi. Czy to pomaga odpowiedziom,
pokaże przebieg z generacją.

### Porównanie z E1

Końcowa konfiguracja E2 to E1 plus wszystkie przyjęte [poprawki](#poprawki): usunięcie
powtarzających się chunków, wyszukiwanie hybrydowe, reranking i naprawa ligatur. Pozostałe
ustawienia (model, embedding, prompt, chunking) są te same co w E1, więc różnice wynikają tylko
z poprawek.

Poprawki włączone w `.env` (usunięcie powtarzających się chunków działa zawsze):

```bash
RETRIEVAL=hybrid
RERANK_MODEL=BAAI/bge-reranker-v2-m3-int8
FIX_PDF_LIGATURES=true
```

Przebieg (indeks zbudowany z tymi ustawieniami) i ocena sędziego:

```bash
make ingest ARGS=--recreate
make eval ARGS=--generate
make judge ARGS="eval/after_second_stage/<wyniki>.json --seed 0"
```

Wyniki: [`eval/after_second_stage/`](eval/after_second_stage/README.md) (odpowiedzi, ustawienia
w polu `config`, oceny sędziego i środowisko).

Metryki automatyczne (E1 → E2):

| | pytań | recall@1 | recall@5 | MRR | refusal_ok | citation_hit | inline_cited | kontekst [znaki] | czas [s] |
|---|---|---|---|---|---|---|---|---|---|
| **wszystkie** | 110 | 0.67 → 0.77 | 0.89 → 0.95 | 0.82 → 0.91 | 0.94 → 1.00 | 0.87 → 0.95 | 0.65 → 0.70 | 1436 → 1640 | 3.04 → 11.00 |
| easy | 80 | 0.74 → 0.86 | 0.96 → 0.99 | 0.83 → 0.92 | 0.96 → 1.00 | 0.89 → 0.97 | 0.61 → 0.66 | 1466 → 1619 | 3.14 → 10.91 |
| multi | 20 | 0.38 → 0.40 | 0.60 → 0.80 | 0.79 → 0.89 | 0.90 → 1.00 | 0.80 → 0.85 | 0.80 → 0.85 | 1296 → 1679 | 3.23 → 12.22 |
| out_of_scope | 10 | – | – | – | 0.80 → 1.00 | – | – | 1478 → 1732 | 1.83 → 9.25 |
| Missing Semester | 50 | 0.77 → 0.85 | 0.94 → 0.98 | 0.89 → 0.95 | 0.96 → 1.00 | 0.92 → 0.98 | 0.72 → 0.78 | 1650 → 1828 | 2.99 → 11.72 |
| MIT 6.0001 | 50 | 0.56 → 0.69 | 0.84 → 0.92 | 0.75 → 0.87 | 0.94 → 1.00 | 0.82 → 0.92 | 0.58 → 0.62 | 1214 → 1435 | 3.33 → 10.63 |

Poprawność według sędziego (E1 → E2). Po obu stronach ten sam sędzia i `seed` 0 – dla E1 to
`*.judge-seed0.jsonl` z kalibracji, a nie ocena ręczna (różni się od niej w 2 pytaniach,
[kalibracja](#automatyczna-ocena-odpowiedzi-llm-as-a-judge)):

| | pytań | poprawna | błędna | poprawna odmowa |
|---|---|---|---|---|
| **wszystkie** | 110 | 81 (74%) → 88 (80%) | 19 (17%) → 12 (11%) | 10 (9%) → 10 (9%) |
| easy | 80 | 73 (91%) → 75 (94%) | 7 (9%) → 5 (6%) | – |
| multi | 20 | 8 (40%) → 13 (65%) | 12 (60%) → 7 (35%) | – |
| out_of_scope | 10 | – | – | 10 (100%) → 10 (100%) |
| Missing Semester | 50 | 41 (82%) → 46 (92%) | 9 (18%) → 4 (8%) | – |
| MIT 6.0001 | 50 | 40 (80%) → 42 (84%) | 10 (20%) → 8 (16%) | – |

Zmiany ocen między E1 a E2 (17 pytań, pozostałe 93 mają tę samą ocenę):
- `błędna` → `poprawna` (12): `course-shell.md:easy-2`, `course-shell.md:easy-3`,
  `debugging-profiling.md:multi-1`, `shipping-code.md:multi-1`, `version-control.md:multi-1`,
  `Lec1.pdf:easy-1`, `Lec1.pdf:multi-1`, `Lec4.pdf:multi-1`, `Lec6.pdf:multi-1`,
  `Lec8.pdf:easy-1`, `Lec10.pdf:multi-1`, `Lec11.pdf:easy-4`. W 8 z nich model dostał więcej
  oczekiwanych źródeł niż w E1 (np. `Lec1.pdf:easy-1` i `Lec4.pdf:multi-1`: z żadnego na
  wszystkie); w pozostałych 4 pokrycie się nie zmieniło, a zmieniła się reszta kontekstu albo
  sama odpowiedź.
- `poprawna` → `błędna` (5, wszystkie z MIT 6.0001): we wszystkich oczekiwane źródło było
  w kontekście (na pozycji [1]) i model je cytował, więc to błędy generacji, nie retrievalu:
  - `Lec10.pdf:easy-3` – model odmawia („kontekst nie podaje złożoności”), choć slajd z odpowiedzią
    jest na [1],
  - `Lec4.pdf:easy-1` – odpowiedź prawie identyczna jak w E1, ale bez słowa „abstraction”, o które
    pytano,
  - `Lec7.pdf:multi-1` – odpowiedź urwana w połowie (`raise ValueError(`),
  - `Lec9.pdf:easy-1` – model pisze o złym stylu zamiast odpowiedzieć, że atrybut zostanie
    utworzony,
  - `Lec9.pdf:multi-1` – kontekst różni się od E1 dwoma slajdami (`p21`, `p23` zamiast `p9`,
    `p11`), a model nazywa atrybuty proceduralne „class variables”.

Czas: odpowiedź trwa średnio 11,0 s zamiast 3,0 s. Większość różnicy to reranking na CPU
(`retrieve_s` 7,2 s na pytanie); generacja wydłużyła się nieznacznie (ok. 3,9 s zamiast ok. 3,0 s)
przez dłuższy kontekst. Oba przebiegi działały na tej samej Ollamie (0.40.15) i tym samym GPU.

Wnioski:
- **pytania `multi`** (najsłabszy punkt E1): 40% → 65% poprawnych. Retrieval częściej daje oba
  oczekiwane fragmenty (recall@5 0.60 → 0.80) i to on stoi za większością poprawionych pytań.
  Recall@1 prawie się nie zmienił (0.38 → 0.40), bo przy dwóch źródłach na pierwszej pozycji
  może być tylko jedno.
- **MIT 6.0001** (gorszy retrieval w E1): recall@1 0.56 → 0.69, ale poprawność rośnie mniej
  (80% → 84%), bo tu są wszystkie 5 pogorszeń – lepszy kontekst nie chroni przed błędami modelu
  przy krótkich, punktowych slajdach.
- **cytowania i odmowy**: `refusal_ok` 1.00 – model nie myli już odmowy z odpowiedzią (w E1
  odmawiał w tekście, a mimo to podawał cytowania), `citation_hit` 0.87 → 0.95. `inline_cited`
  rośnie tylko do 0.70 – znaczniki `[n]` w tekście zależą od promptu, którego w E2 nie
  zmienialiśmy.
- **koszt**: czas odpowiedzi ok. 3,6× dłuższy (reranking na CPU) i dodatkowy model (~0,6 GB).
  Na laptopie 8–16 GB to akceptowalne do nauki z terminala, ale jest to największy koszt E2.
- **błędy, które zostały** (12): w każdym model widział co najmniej połowę oczekiwanych źródeł
  (7 – wszystkie, 5 pytań `multi` – jedno z dwóch). To głównie błędy generacji: pominięta część
  pytania (5), sprzeczność z materiałem (3), niepotrzebna odmowa (2) i urwane odpowiedzi (2).
  Kierunki dla E3: agent może doczytać brakujący fragment (`read_source`, drugie wyszukiwanie dla
  drugiej części pytania `multi`), a poprawka promptu (znaczniki `[n]`, odpowiedź na każdą część
  pytania) zostaje do zrobienia.

## Starter

Projekt jest forkiem startera RAG `idm-rag-starter` przygotowanego przez prowadzącego kurs.
Oryginalny README startera: [README.starter.md](README.starter.md).
