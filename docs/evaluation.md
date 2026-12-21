# Zbiór testowy i ewaluacja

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
