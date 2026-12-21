# Etap 2: poprawa jakości

## Automatyczna ocena odpowiedzi (LLM-as-a-judge)

Ręczna ocena 110 odpowiedzi przy każdym przebiegu E2 i E3 jest za droga, więc ocenę przejmuje
sędzia – LLM z tymi samymi ocenami co ocena ręczna (`poprawna` / `błędna` / `poprawna_odmowa`).
Przed dalszym użyciem sprawdziliśmy go na przebiegu bazowym, dla którego mamy oceny ludzkie. Jak
działa i jak go uruchomić: [LLM-as-a-judge](evaluation.md#llm-as-a-judge).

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
[`eval/runs/e1/first_version/`](../eval/runs/e1/first_version/README.md)):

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

## Poprawki

Kolejne zmiany wybieramy na podstawie analizy błędów retrievalu z E1
([`eval/runs/e1/first_version/retrieval_misses.md`](../eval/runs/e1/first_version/retrieval_misses.md)). Każdą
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

### Usunięcie powtarzających się chunków

Część miejsc w kontekście zajmowały chunki bez nowej treści: strona licencyjna OCW, identyczna
w każdym z 12 PDF-ów (przy `Lec1.pdf:easy-1` całe top 5 to jej kopie), i krótkie chunki – np. sam
nagłówek – powtórzone w całości w overlapie następnego (błąd sklejania w chunkingu `recursive`).
Teraz identyczny blok zostaje tylko raz, a krótki kawałek dokleja się do następnego. Żaden tekst
nie znika z indeksu (985 → 969 chunków).

Wynik ([`eval/runs/e2/chunk_cleanup/`](../eval/runs/e2/chunk_cleanup/README.md)): 5 pytań lepiej, żadne gorzej.
**Stosujemy.**

### Wyszukiwanie hybrydowe (embeddingi + BM25)

Embedding gubi dokładne słowa – rzadkie nazwy, komendy i flagi; np. przy pytaniu o przykład
z projektorem (`Lec4.pdf:multi-1`) żaden z oczekiwanych slajdów nie trafił do top 5. Dodaliśmy
BM25 jako wektor sparse w Qdrancie (`bm25.py`, bez dodatkowego modelu); obie metody zwracają po
20 kandydatów, a listy łączy fuzja RRF.

Wynik ([`eval/runs/e2/hybrid/`](../eval/runs/e2/hybrid/README.md)): 19 pytań lepiej, 12 gorzej. W średnich niewiele
(MRR +0.012), ale pytania `multi` wyraźnie zyskują (recall@5 0.600 → 0.725), a pytanie
z projektorem ma oba slajdy na pozycjach 1 i 2. Pogorszenia to szum BM25 bez stemmingu („exceptions”
nie pasuje do „exception”); sam BM25 jest gorszy od embeddingów, więc tylko w połączeniu.
**Stosujemy** – tani i pomaga pytaniom `multi`.

### Reranking cross-encoderem

Embedding koduje pytanie i chunk osobno, więc właściwy chunk bywa wśród kandydatów, ale nisko.
Cross-encoder (`BAAI/bge-reranker-v2-m3-int8`, ~0,6 GB, na CPU) czyta pytanie razem z każdym
z 20 kandydatów i ustala nową kolejność.

Wynik ([`eval/runs/e2/rerank/`](../eval/runs/e2/rerank/README.md)): największy zysk w E2 – 23 pytania lepiej,
10 gorzej, recall@1 0.690 → 0.760, MRR 0.843 → 0.907; znikają też prawie wszystkie pogorszenia
z BM25. Reranking bez BM25 daje w średnich prawie to samo, ale z BM25 pytania `multi` wypadają
lepiej (recall@5 0.725 → 0.800). Koszt: ok. 7 s retrievalu na pytanie. **Stosujemy.**

### Naprawa ligatur w PDF-ach

W 4 PDF-ach MIT 6.0001 ligatury „ti” i „ft” wyciągają się jako pojedyncze znaki (`operaAons`,
`exponen;al`, `a_er`). Błąd jest w samych plikach (tabela znaków fontu), więc inny parser nie
pomoże. Dla każdego PDF-a ustalamy, który znak zastępuje ligaturę (słowo po zamianie musi być
w słowniku korpusu), i naprawiamy tekst przed chunkingiem: 282 zamiany, bez fałszywych (podgląd:
`uv run python scripts/show_blocks.py --ligatures`). `source_ids` się nie zmieniają.

Wynik ([`eval/runs/e2/ligatures/`](../eval/runs/e2/ligatures/README.md)): 2 pytania lepiej, 2 gorzej – przy
rerankingu właściwe chunki były wysoko już z zepsutymi słowami. **Stosujemy**, bo model dostaje
w kontekście czysty tekst.

## Porównanie z E1

Końcowa konfiguracja E2 to E1 z czterema poprawkami powyżej; model, embedding, prompt i chunking
są bez zmian. Przebieg z generacją i oceną sędziego:
[`eval/runs/e2/after_second_stage/`](../eval/runs/e2/after_second_stage/README.md).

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
