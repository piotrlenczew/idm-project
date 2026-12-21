# Etap 3: agent z tool callingiem

## Poprawka przed agentem: ucięte odpowiedzi

Kilka odpowiedzi urywało się w pół zdania na cudzysłowie przepisanym ze źródła: przy structured
output `native` model wpisywał `"` bez escapowania, co kończyło pole `answer`. Dodaliśmy do
promptu regułę, żeby zapisywać go jako `\"`. Wynik ([`eval/runs/e3/quote_fix/`](../eval/runs/e3/quote_fix/README.md)):
żadna odpowiedź nie jest ucięta, sędzia 88 → 89 poprawnych. Ten przebieg jest punktem
odniesienia dla agenta.

## Agent

Agent (`make agent`, `make eval ARGS=--agent`) zaczyna od tego samego retrievalu co RAG, a potem
model sam decyduje, czy dobrać fragmenty: `search_docs(query)` wyszukuje osobno część pytania,
której kontekst nie pokrywa, a `read_next(n)` doczytuje chunk następujący po fragmencie [n]
(dalszy ciąg sekcji albo następny slajd). Odpowiedź końcową pisze ten sam prompt co w RAG, ze
wszystkimi zebranymi fragmentami. Pomiar przy limitach: 2 rundy narzędzi, do 10 fragmentów,
3 fragmenty na dodatkowe wyszukiwanie ([`eval/runs/e3/agent/`](../eval/runs/e3/agent/README.md)):

| | RAG | agent |
|---|---|---|
| sędzia: poprawna / błędna / poprawna_odmowa | 89 / 11 / 10 | 94 / 6 / 10 |
| pytania `multi` poprawne | 14 / 20 | 18 / 20 |
| latencja odpowiedzi | 12.0 s | 15.6 s |

Agent naprawia część pytań złożonych i takich, w których odpowiedź jest w następnym chunku. Jedną
odpowiedź pogorszył (wyszukiwanie znalazło slajd z tematami całego kursu zamiast wykładu), a część
pozostałych zmian to szum modelu i sędziego. Model woła narzędzie prawie przy każdym pytaniu,
także przy łatwych i spoza materiałów, stąd dłuższy czas odpowiedzi.

## Próba: zmieniony prompt odpowiedzi (odrzucona)

Część błędów to generacja: odpowiedź jest w kontekście, a model pisze, że materiały jej nie
podają, albo dokłada własne rozumowanie. Sprawdziliśmy prompt, który każe zaczynać od
bezpośredniej odpowiedzi i odmawiać tylko wtedy, gdy żaden fragment nie dotyczy pytania
([`eval/runs/e3/answer_prompt/`](../eval/runs/e3/answer_prompt/README.md)). Sędzia: RAG 89 → 89 poprawnych, agent
94 → 93. Prompt naprawia błędy, dla których powstał, ale skraca inne odpowiedzi tak, że gubią
sedno, więc zostaliśmy przy poprzednim prompcie. Druga wersja, bez reguły o bezpośredniej
odpowiedzi, weszła do [wersji końcowej](#wersja-końcowa-poprawiony-prompt-odpowiedzi).

## Agent, który sam szuka (`AGENT_MODE=autonomous`)

Drugi wariant agenta realizuje plan narzędzi z [Zadania agenta w E3](e1-baseline.md#zadanie-agenta-w-e3): nie ma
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

Wynik ([`eval/runs/e3/agent_autonomous/`](../eval/runs/e3/agent_autonomous/README.md)): sędzia
90 / 10 / 10 – lepiej niż RAG (89), gorzej niż agent ze startowym retrievalem (94); domyślnym
trybem zostaje `assisted` – szczegóły w [Porównaniu z E2](#porównanie-z-e2).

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

## Porównanie z E2

Porównujemy trzy sposoby zbierania kontekstu na tym samym zestawie 110 pytań. Model, embedding,
indeks, retrieval (hybrid + reranking) i prompt odpowiedzi końcowej są we wszystkich takie same:
- **RAG** – system po E2 z [poprawką cudzysłowów](#poprawka-przed-agentem-ucięte-odpowiedzi)
  ([`eval/runs/e3/quote_fix/`](../eval/runs/e3/quote_fix/README.md)),
- **assisted** – [agent ze startowym retrievalem](#agent)
  ([`eval/runs/e3/agent/`](../eval/runs/e3/agent/README.md)),
- **autonomous** – [agent, który sam szuka](#agent-który-sam-szuka-agent_modeautonomous)
  ([`eval/runs/e3/agent_autonomous/`](../eval/runs/e3/agent_autonomous/README.md)).

Retrieval porównujemy przez `context_recall` (część oczekiwanych źródeł w kontekście odpowiedzi).
Pomijamy recall@k i MRR: oceniają jedną listę wyników wyszukiwania pytaniem, a agenci zbierają
fragmenty z kilku wyszukiwań. Więcej fragmentów może `context_recall` tylko podnieść, więc
czytamy go razem z ich liczbą.

Metryki automatyczne (RAG / assisted / autonomous). `context_recall` dla RAG i assisted
policzono z zapisanych fragmentów (pierwsze `TOP_K` z `retrieved` albo `context`), bo te
przebiegi powstały przed dodaniem tej metryki:

| | pytań | context_recall | refusal_ok | citation_hit | inline_cited | fragmenty | wywołania narzędzi | czas [s] |
|---|---|---|---|---|---|---|---|---|
| **wszystkie** | 110 | 0.94 / 0.96 / 0.92 | 1.00 / 0.99 / 0.97 | 0.96 / 0.96 / 0.92 | 0.91 / 0.91 / 0.81 | 4 / 5.45 / 5.11 | – / 1.44 / 2.44 | 12.0 / 15.6 / 17.0 |
| easy | 80 | 0.99 / 0.99 / 0.95 | 1.00 / 1.00 / 0.96 | 0.96 / 0.96 / 0.93 | 0.90 / 0.90 / 0.79 | 4 / 5.11 / 4.21 | – / 1.32 / 2.08 | 12.8 / 14.4 / 15.4 |
| multi | 20 | 0.78 / 0.85 / 0.80 | 1.00 / 1.00 / 1.00 | 0.95 / 0.95 / 0.90 | 0.95 / 0.95 / 0.90 | 4 / 6.00 / 7.30 | – / 1.60 / 3.20 | 10.4 / 18.2 / 21.4 |
| out_of_scope | 10 | – | 1.00 / 0.90 / 1.00 | – | – | 4 / 7.00 / 7.90 | – / 2.00 / 3.90 | 9.2 / 20.5 / 20.8 |
| Missing Semester | 50 | 0.98 / 0.99 / 0.98 | 1.00 / 1.00 / 1.00 | 0.98 / 0.98 / 1.00 | 0.88 / 0.88 / 0.88 | 4 / 5.12 / 4.84 | – / 1.26 / 2.22 | 15.8 / 14.5 / 16.8 |
| MIT 6.0001 | 50 | 0.91 / 0.93 / 0.86 | 1.00 / 1.00 / 0.94 | 0.94 / 0.94 / 0.84 | 0.94 / 0.94 / 0.74 | 4 / 5.46 / 4.82 | – / 1.50 / 2.38 | 8.8 / 15.8 / 16.4 |

Poprawność według sędziego (RAG / assisted / autonomous):

| | pytań | poprawna | błędna | poprawna odmowa |
|---|---|---|---|---|
| **wszystkie** | 110 | 89 / 94 / 90 | 11 / 6 / 10 | 10 / 10 / 10 |
| easy | 80 | 75 / 76 / 75 | 5 / 4 / 5 | – |
| multi | 20 | 14 / 18 / 15 | 6 / 2 / 5 | – |
| out_of_scope | 10 | – | 0 / 0 / 0 | 10 / 10 / 10 |
| Missing Semester | 50 | 45 / 48 / 48 | 5 / 2 / 2 | – |
| MIT 6.0001 | 50 | 44 / 46 / 42 | 6 / 4 / 8 | – |

Użycie narzędzi (wywołania modelu, bez startowego retrievalu agenta assisted):

| | assisted | autonomous |
|---|---|---|
| wywołań na pytanie (średnio) | 1.44 | 2.44 |
| pytań bez żadnego wywołania | 2 / 110 | 0 / 110 |
| pytań z wyczerpanym limitem rund | 50 / 110 (limit 2) | 20 / 110 (limit 4) |
| `search_docs` | 84 | 137 |
| `read_next` | 74 | – |
| `keyword_search` | – | 41 |
| `read_source` | – | 89 |
| `list_sources` | – | 2 |
| błędne wywołania (zły argument, nieznane narzędzie) | 0 | 1 |
| powtórzone identyczne wywołania | – (nie liczone) | 7 |

Pytania, w których wyniki się różnią (autonomous względem assisted): 2 lepiej, 6 gorzej.
Przykłady:
- `Lec10.pdf:easy-2` – agent dwa razy szukał `"lower-order terms ignored complexity"`, nie
  znalazł slajdu (`context_recall` = 0) i odmówił, choć retrieval całym pytaniem go znajduje,
- `Lec8.pdf:multi-1` – znalazł definicję abstrakcji danych, ale nie slajd z interfejsem listy,
  więc napisał, że materiały tego nie opisują,
- `Lec10.pdf:easy-3` i `Lec12.pdf:easy-2` (lepiej) – wcześniejsze błędy generacji; odpowiedź
  powstała z tych samych slajdów, inaczej sformułowana.

Pozostałe pogorszenia: `Lec6.pdf:multi-1` (bez slajdu `p10` model uznał przypadek bazowy za
odpowiednik kroku indukcyjnego), `Lec3.pdf:easy-1` (odpowiedź ucięta na cudzysłowie) oraz szum
generacji i sędziego (`Lec4.pdf:easy-1`, `Lec9.pdf:multi-1`). Szczegóły:
[`eval/runs/e3/agent_autonomous/`](../eval/runs/e3/agent_autonomous/README.md).

Wnioski:
- **autonomous a assisted**: autonomous jest gorszy o 4 poprawne odpowiedzi (90 wobec 94), po
  odjęciu szumu o ok. 3. Ten sam kierunek pokazuje `context_recall` (0.92 wobec 0.96), który nie
  zależy od generacji ani sędziego. Startowy retrieval szuka całym pytaniem przez hybrid +
  reranking (recall@5 = 0.95) – to najmocniejsza część systemu z E2. Autonomous z niej rezygnuje
  i polega na zapytaniach pisanych przez model 4B, które są krótsze i gubią słowa z pytania.
  Cała strata jest na slajdach MIT 6.0001 (42 wobec 46 poprawnych, `context_recall` 0.86 wobec
  0.93); na notatkach Missing Semester oba warianty mają 48 poprawnych,
- **pytania `multi`**: 15 / 20 – lepiej niż RAG (14), gorzej niż assisted (18). Agent zwykle szuka
  osobno każdej części pytania (w 15 z 20 pytań co najmniej dwa różne zapytania), ale bez
  startowego retrievalu część oczekiwanych slajdów mu umyka (`context_recall` 0.80 wobec 0.85),
- **pytania spoza materiałów**: wszystkie 10 odmów poprawnych, ale dopiero po średnio 3.9
  wywołaniach (20.8 s) – agent szuka do wyczerpania rund, zanim uzna, że materiały tego nie
  obejmują,
- **jak model korzysta z narzędzi**: woła narzędzia przy każdym pytaniu, najczęściej
  `search_docs`, potem `read_source`; `keyword_search` rzadziej, a `list_sources` prawie wcale
  (2 razy), więc filtr po plikach praktycznie nie jest używany. Słabe strony to powtarzanie
  identycznych wywołań (7) i wyczerpywanie limitu rund (20 pytań),
- **koszt**: 2.44 wywołania na pytanie wobec 1.44 i czas odpowiedzi 17.0 s wobec 15.6 s (RAG:
  12.0 s) – mimo dwa razy większego limitu rund agent znajduje mniej,
- **wersja końcowa**: domyślnym trybem zostaje `assisted` (`AGENT_MODE=assisted`): łączy
  najmocniejszą część RAG (retrieval całym pytaniem) z narzędziami, które uzupełniają tylko
  braki (druga część pytania, dalszy ciąg chunka), i jest tańszy. `autonomous` zostaje jako
  opcja. Zastrzeżenia: zestaw testowy może sprzyjać startowemu retrievalowi (pytania pisane
  z pojedynczych bloków, często słowami źródła), wynik może zależeć od modelu (testowaliśmy
  tylko `qwen3.5:4b`), a każdy wariant mierzyliśmy jednym przebiegiem.

## Wersja końcowa: poprawiony prompt odpowiedzi

Po porównaniu sprawdziliśmy z agentem `assisted` drugą wersję promptu odpowiedzi: bez reguły
o bezpośredniej odpowiedzi z [odrzuconej próby](#próba-zmieniony-prompt-odpowiedzi-odrzucona),
z regułami „odpowiedz na każdą część pytania, bez wniosków spoza fragmentów”, „odpowiedź może być
w tytule slajdu, liście albo kodzie” i „odmawiaj tylko, gdy żaden fragment nie dotyczy pytania”
([`eval/runs/e3/agent_prompt/`](../eval/runs/e3/agent_prompt/README.md)):

| | agent, stary prompt | agent, nowy prompt |
|---|---|---|
| sędzia: poprawna / błędna / poprawna_odmowa | 94 / 6 / 10 | 96 / 4 / 10 |
| pytania `multi` poprawne | 18 / 20 | 18 / 20 |
| latencja odpowiedzi | 15.6 s | 18.9 s |

Dwie odpowiedzi poprawione, żadna pogorszona. To wersja końcowa projektu: `AGENT_MODE=assisted`
z nowym promptem. Porównanie trzech wariantów wyżej zostaje przy starym prompcie (RAG
i `autonomous` nie były mierzone z nowym).

### Pozostałe błędy

Generacja – odpowiedź jest w kontekście, ale model jej nie podaje:
- `Lec10.pdf:easy-3` (złożoność sprawdzania, czy lista jest podzbiorem innej) – odpowiedzią jest
  tytuł slajdu we fragmencie [1] („QUADRATIC COMPLEXITY”), a model pisze, że złożoność nie jest
  podana wprost. Reguła o tytule slajdu w nowym prompcie tego nie zmieniła,
- `Lec2.pdf:easy-2` (czy zawsze można użyć `while` zamiast `for`) – slajd ma obie wersje: „can
  rewrite a for loop using a while loop” i „may not be able to rewrite a while loop using a for
  loop”; model odpowiada „No” na podstawie zdania o odwrotnym kierunku. Błędne we wszystkich
  przebiegach.

Retrieval – potrzebnego fragmentu nie ma w kontekście:
- `command-line-environment.md:multi-1` – druga część pytania („customized and reproducible
  across machines”) dotyczy sekcji `## Aliases and Dotfiles`, której słowa pytania nie opisują;
  nie znajduje jej ani startowy retrieval, ani `search_docs`, więc model cytuje ćwiczenia z innego
  wykładu (`shipping-code.md`: venv, Docker),
- `Lec1.pdf:multi-1` – tematy wykładu są na slajdzie „TODAY” (`p2`), którego nic nie znajduje;
  `search_docs` znajduje slajd „TOPICS” (`p8`) z tematami całego kursu z tego samego pliku i model
  bierze go za tematy wykładu. RAG bez narzędzi odpowiadał tu poprawnie.

Przetestowane zmiany promptu nie naprawiły dwóch pierwszych, a dodatkowe wyszukiwanie agenta nie
znalazło brakujących fragmentów w dwóch ostatnich.
