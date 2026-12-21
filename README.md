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

1. **E1 – system bazowy** (zrobione, [opis](docs/e1-baseline.md)): działający end-to-end
   na przykładowych materiałach, zestaw testowy (110 pytań) i pierwszy pomiar,
2. **E2 – poprawa jakości** (zrobione, [opis](docs/e2-quality.md)): automatyczna ocena
   odpowiedzi (LLM-as-a-judge), poprawki retrievalu, chunkingu i parsowania PDF (usunięcie
   powtarzających się chunków, wyszukiwanie hybrydowe, reranking, naprawa ligatur; prompt bez
   zmian); pomiar na tym samym zestawie i porównanie z E1,
3. **E3 – agent z tool callingiem** (zrobione, [opis](docs/e3-agent.md)): model sam wybiera
   narzędzia; dwa warianty (ze startowym retrievalem – domyślny – i bez niego), porównanie z E2
   na tym samym zestawie.

## Uruchomienie

Wymagania: [Ollama](https://ollama.com/) zainstalowana natywnie (nie w Dockerze) z oknem kontekstu
`OLLAMA_CONTEXT_LENGTH=8192` (jak je ustawić:
[README startera](docs/starter.md#okno-kontekstu-ollamy--koniecznie-przeczytaj)), Docker (Qdrant)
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
Szybciej, kosztem jakości retrievalu: puste `RERANK_MODEL=` w `.env` ([Poprawki](docs/e2-quality.md#poprawki)).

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

## Ewaluacja

110 pytań w `eval/golden.jsonl` (80 łatwych, 20 wymagających dwóch fragmentów, 10 spoza
materiałów). `make eval` mierzy retrieval, `make eval ARGS=--generate` także odpowiedzi
(`ARGS=--agent` – odpowiedzi agenta), a `make judge` ocenia je przez LLM-as-a-judge. Zbiór,
metryki, ocena ręczna i konfiguracja sędziego: [docs/evaluation.md](docs/evaluation.md).
Przebiegi zostawione w repozytorium są w `eval/runs/<etap>/` (`e1`, `e2`, `e3`), każdy z `README.md`
opisującym przebieg i środowisko.

Wyniki w skrócie (poprawność według sędziego na 110 pytaniach, średni czas odpowiedzi):

| wersja | poprawna / błędna / poprawna odmowa | pytania `multi` poprawne | czas [s] |
|---|---|---|---|
| [E1 – system bazowy](docs/e1-baseline.md#pomiar-bazowy) | 81 / 19 / 10 | 8 / 20 | 3.0 |
| [E2 – retrieval hybrydowy z rerankingiem](docs/e2-quality.md#porównanie-z-e1) | 88 / 12 / 10 | 13 / 20 | 11.0 |
| [E2 + poprawka cudzysłowów (punkt odniesienia E3)](docs/e3-agent.md#poprawka-przed-agentem-ucięte-odpowiedzi) | 89 / 11 / 10 | 14 / 20 | 12.0 |
| [E3 – agent ze startowym retrievalem](docs/e3-agent.md#agent) | 94 / 6 / 10 | 18 / 20 | 15.6 |
| [E3 – agent, który sam szuka](docs/e3-agent.md#porównanie-z-e2) | 90 / 10 / 10 | 15 / 20 | 17.0 |
| [E3 – agent ze startowym retrievalem + poprawiony prompt (wersja końcowa)](docs/e3-agent.md#wersja-końcowa-poprawiony-prompt-odpowiedzi) | 96 / 4 / 10 | 18 / 20 | 18.9 |

## Dokumentacja

| dokument | zawartość |
|---|---|
| [docs/evaluation.md](docs/evaluation.md) | zbiór testowy, metryki, ocena ręczna, LLM-as-a-judge (z konfiguracją Vertex AI) |
| [docs/e1-baseline.md](docs/e1-baseline.md) | E1: temat, plan agenta, pomiar bazowy i wnioski |
| [docs/e2-quality.md](docs/e2-quality.md) | E2: kalibracja sędziego, poprawki retrievalu i parsowania, porównanie z E1 |
| [docs/e3-agent.md](docs/e3-agent.md) | E3: agent (oba tryby), narzędzia, ustawienia, porównanie z RAG |
| [docs/starter.md](docs/starter.md) | oryginalny README startera RAG od prowadzącego (archiwum) |
| [AGENTS.md](AGENTS.md) | architektura, kontrakty i konwencje – dla agentów kodujących |

## Starter

Projekt jest forkiem startera RAG `idm-rag-starter` przygotowanego przez prowadzącego kurs.
Oryginalny README startera: [docs/starter.md](docs/starter.md).
