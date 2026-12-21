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
sedno, więc zostaliśmy przy poprzednim prompcie.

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

Wynik (`eval/runs/e3/agent_autonomous/`): … – szczegóły w [Porównaniu z E2](#porównanie-z-e2).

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

<!-- SZABLON – do uzupełnienia po przebiegu agenta autonomicznego:
1. Zacommitować kod, w .env ustawić AGENT_MODE=autonomous, uruchomić `make eval ARGS=--agent`.
2. Ocena sędziego: `make judge ARGS="eval/results/<wyniki>_agent-autonomous_<model>.json --seed 0"`.
3. Przenieść wyniki do eval/runs/e3/agent_autonomous/ z README.md (wzór: eval/runs/e1/first_version/README.md)
   i zamienić `eval/runs/e3/agent_autonomous/` wyżej na link do tego README.
4. Uzupełnić pola „…” (średnie z sekcji podsumowania w pliku .md wyników, oceny z podsumowania
   `make judge`), napisać wnioski, dopisać wiersz w tabeli wyników README, oznaczyć E3 jako
   zrobione (README – Cel, AGENTS.md – Etapy projektu) i usunąć ten komentarz.
Kolumny RAG i agenta ze startowym retrievalem są wypełnione z eval/runs/e3/quote_fix/ i
eval/runs/e3/agent/. Ich context_recall policzono z zapisanych fragmentów (RAG: pierwsze TOP_K
z `retrieved`, agent: `context`), bo te przebiegi powstały przed dodaniem tej metryki. -->

Porównujemy trzy sposoby zbierania kontekstu na tym samym zestawie 110 pytań. Model, embedding,
indeks, retrieval (hybrid + reranking) i prompt odpowiedzi końcowej są we wszystkich takie same:
- **RAG** – system po E2 z [poprawką cudzysłowów](#poprawka-przed-agentem-ucięte-odpowiedzi)
  ([`eval/runs/e3/quote_fix/`](../eval/runs/e3/quote_fix/README.md)),
- **assisted** – [agent ze startowym retrievalem](#agent)
  ([`eval/runs/e3/agent/`](../eval/runs/e3/agent/README.md)),
- **autonomous** – [agent, który sam szuka](#agent-który-sam-szuka-agent_modeautonomous)
  (`eval/runs/e3/agent_autonomous/`).

Metryki automatyczne (RAG / assisted / autonomous). `context_recall` to część oczekiwanych źródeł
wśród fragmentów, z których powstała odpowiedź:

| | pytań | context_recall | refusal_ok | citation_hit | inline_cited | fragmenty | wywołania narzędzi | czas [s] |
|---|---|---|---|---|---|---|---|---|
| **wszystkie** | 110 | 0.94 / 0.96 / … | 1.00 / 0.99 / … | 0.96 / 0.96 / … | 0.91 / 0.91 / … | 4 / 5.45 / … | – / 1.44 / … | 12.0 / 15.6 / … |
| easy | 80 | 0.99 / 0.99 / … | 1.00 / 1.00 / … | 0.96 / 0.96 / … | 0.90 / 0.90 / … | 4 / 5.11 / … | – / 1.32 / … | 12.8 / 14.4 / … |
| multi | 20 | 0.78 / 0.85 / … | 1.00 / 1.00 / … | 0.95 / 0.95 / … | 0.95 / 0.95 / … | 4 / 6.00 / … | – / 1.60 / … | 10.4 / 18.2 / … |
| out_of_scope | 10 | – | 1.00 / 0.90 / … | – | – | 4 / 7.00 / … | – / 2.00 / … | 9.2 / 20.5 / … |
| Missing Semester | 50 | 0.98 / 0.99 / … | 1.00 / 1.00 / … | 0.98 / 0.98 / … | 0.88 / 0.88 / … | 4 / 5.12 / … | – / 1.26 / … | 15.8 / 14.5 / … |
| MIT 6.0001 | 50 | 0.91 / 0.93 / … | 1.00 / 1.00 / … | 0.94 / 0.94 / … | 0.94 / 0.94 / … | 4 / 5.46 / … | – / 1.50 / … | 8.8 / 15.8 / … |

Poprawność według sędziego (RAG / assisted / autonomous):

| | pytań | poprawna | błędna | poprawna odmowa |
|---|---|---|---|---|
| **wszystkie** | 110 | 89 / 94 / … | 11 / 6 / … | 10 / 10 / … |
| easy | 80 | 75 / 76 / … | 5 / 4 / … | – |
| multi | 20 | 14 / 18 / … | 6 / 2 / … | – |
| out_of_scope | 10 | – | 0 / 0 / … | 10 / 10 / … |
| Missing Semester | 50 | 45 / 48 / … | 5 / 2 / … | – |
| MIT 6.0001 | 50 | 44 / 46 / … | 6 / 4 / … | – |

Użycie narzędzi (wywołania modelu, bez startowego retrievalu agenta assisted):

| | assisted | autonomous |
|---|---|---|
| wywołań na pytanie (średnio) | 1.44 | … |
| pytań bez żadnego wywołania | 2 / 110 | … |
| `search_docs` | 84 | … |
| `read_next` | 74 | – |
| `keyword_search` | – | … |
| `read_source` | – | … |
| `list_sources` | – | … |
| błędne wywołania (zły argument, nieznane narzędzie) | 0 | … |
| powtórzone identyczne wywołania | – (nie liczone) | … |

Pytania, w których wyniki się różnią (autonomous względem assisted): … lepiej, … gorzej.
Przykłady:
- … – …,
- … – ….

Wnioski:
- **autonomous a assisted**: …,
- **pytania `multi`**: …,
- **pytania spoza materiałów**: …,
- **jak model korzysta z narzędzi**: …,
- **koszt**: …,
- **wersja końcowa**: … (który wariant zostaje domyślny i dlaczego).
