# AGENTS.md

Kontekst dla agentów kodujących (Claude Code, Codex, Cursor, Copilot…) pracujących w tym repo.
Czytaj w całości przed zmianami. Instrukcje dla ludzi: `README.md`, opis etapów i ewaluacji: `docs/`.

## Cel projektu

Aplikacja wspierająca naukę na podstawie dostarczonych materiałów: odpowiada na pytania opierając
twierdzenia modelu na cytowanych fragmentach źródeł. Projekt zespołowy (2 osoby) na kurs
„Inżynieria dużych modeli językowych” (WEiTI PW), zbudowany na starterze RAG od prowadzącego.
Działa lokalnie (Ollama + Qdrant) i jest używana z terminala – bez frontendu.

Wykłady Missing Semester 2026 i MIT 6.0001 to przykładowy zestaw materiałów do nauki używany do oceny jakości aplikacji
(pobierany przez `scripts/fetch_corpus.py`).

Etapy projektu:
1. E1 – system bazowy: działający end-to-end, zestaw testowy i pierwszy pomiar (zrobione,
   przebieg w `eval/runs/e1/first_version/`),
2. E2 – poprawa jakości (retrieval, chunking, parsowanie PDF; prompt bez zmian), ocena odpowiedzi
   przy pomocy LLM-as-a-judge, porównanie z E1 (zrobione, poprawki w `eval/runs/e2/chunk_cleanup/`,
   `eval/runs/e2/hybrid/`, `eval/runs/e2/rerank/`, `eval/runs/e2/ligatures/`, przebieg końcowy
   w `eval/runs/e2/after_second_stage/`),
3. E3 – agent z tool callingiem (model sam wybiera narzędzia; plan narzędzi w `docs/e1-baseline.md`,
   opis w `docs/e3-agent.md`), porównanie z E2 na tym samym zestawie (zrobione: domyślny
   `AGENT_MODE=assisted` w `eval/runs/e3/agent/`, wariant `autonomous`
   w `eval/runs/e3/agent_autonomous/`, punkt odniesienia RAG w `eval/runs/e3/quote_fix/`;
   wersja końcowa – assisted z poprawionym promptem odpowiedzi – w `eval/runs/e3/agent_prompt/`).

Wybieraj proste, jawne rozwiązania zamiast sprytnych abstrakcji. Repo musi działać na laptopach 8–16 GB
(macOS/Windows/Linux).

## Architektura

Kod w `src/rag/` jest podzielony na podpakiety według etapów potoku (testy w `tests/` mają te
same podkatalogi):

```
cli.py ──► indexing/ingest.py ──► indexing/normalize.py ──► indexing/chunking.py
   │              └─► retrieval/embeddings.py, retrieval/bm25.py ──► retrieval/store.py (Qdrant)
   │
   ├─► generation/generate.py ──► retrieval/retrieve.py ──► embeddings.py, bm25.py, store.py,
   │          │                                            rerank.py (FastEmbed)
   │          └─► generation/structured.py ──► generation/llm.py (OpenAI SDK, base_url z .env)
   ├─► agent/ ──────► loop.py (run_agent: pętla i odpowiedź końcowa jak w RAG – generate.py, llm.py),
   │                  assisted.py (AGENT_MODE=assisted: startowy retrieval, search_docs, read_next),
   │                  autonomous.py (AGENT_MODE=autonomous: narzędzia z retrieval/sources.py
   │                  i retrieval/retrieve.py), tools.py (wykonanie wywołań narzędzi),
   │                  state.py (kroki i zebrane fragmenty)
   ├─► evaluation/eval.py ──► retrieve.py, generate.py, agent/
   ├─► evaluation/judge.py ──► eval.py, grades.py (LLM-as-a-judge)
   └─► check.py ──► wszystko powyżej (smoke test)
config.py – jedyne źródło ustawień (dataclass `Settings` z .env)
```

Nowy moduł trafia do podpakietu swojego etapu; `cli.py`, `config.py` i `check.py` zostają
w `src/rag/`, bo dotyczą wszystkich etapów.

Dane i skrypty:
- `{DATA_DIR}/<korpus>/` (DATA_DIR to domyślnie `data/raw/`) – korpus pobierany przez `scripts/fetch_corpus.py`
  (poza repozytorium), który indeksuje `make ingest`.
- `data/sample/` – mały zestaw do testów (używa go `eval/golden_sample.jsonl`). **Nie indeksuj go
  razem z korpusem.**
- `eval/golden.jsonl` – złoty zestaw pytań projektu (opis w `docs/evaluation.md`). Pytania pisze człowiek;
  nie generuj ich ani nie zmieniaj bez prośby.
- `scripts/` – `fetch_corpus.py` (tylko pobiera pliki), `show_blocks.py` (wynik parsowania przed
  chunkingiem), `build_golden.py` (losuje bloki według rozkładu i dopisuje pytania do złotego zestawu),
  `grade_answers.py` (ręczna ocena odpowiedzi z przebiegu ewaluacji; plik `<wyniki>.grades.jsonl`
  obok wyników).

Kluczowe kontrakty:
- **Chunk payload** w Qdrancie: `text`, `source`, `page`|`section`, `source_ids` (lista), `chunking`,
  `chunk_index`, `start` i `length` (położenie chunka w tekście bloku), `embed_model`. Wektory
  nazwane `dense` (embedding) i `bm25` (sparse, wartości z `bm25.document_vector`, IDF liczy Qdrant).
- **`source_ids`** są niezależne od chunkingu (`plik.pdf#p3`, `plik.md#Sekcja`, `plik.txt`, gdzie
  `plik` to ścieżka względem `DATA_DIR` – `ingest.source_name`, np. `mit-6-0001/MIT6_0001F16_Lec1.pdf#p3`;
  powtórzony w pliku nagłówek dostaje numer: `plik.md#Debugging (2)`);
  złote zbiory w `eval/*.jsonl` się do nich odwołują. Zmiana formatu = aktualizacja złotych zbiorów.
- **Parsowanie i normalizacja** (`ingest.load_*`, `normalize.py`) wyznaczają bloki i ich tekst.
  Wyniki ewaluacji zapisują chunki tylko jako `source_ids` + `start`/`length` w tekście bloku, więc
  zmiana parsowania albo normalizacji psuje odtwarzanie tekstu ze starszych wyników (a zmiana
  podziału na bloki może unieważnić `source_ids` w złotych zbiorach). Nie zmieniaj ich przy okazji –
  najpierw uzgodnij to z użytkownikiem.
- **Cytowania**: model zwraca numery fragmentów kontekstu (`Answer.citations`), mapowanie na źródła
  robi kod (`RagResult.cited_hits`). Nie każ modelowi przepisywać nazw plików.
- **Structured output**: zawsze przez `structured.complete_structured()` (`auto`: native → prompt;
  `tool` tylko jawnie w `.env`). Nie wywołuj `response_format` bezpośrednio – nie działa na Ollamie z runnerem MLX.
  Wyjątek: sędzia (`judge.py`), który używa `response_schema` natywnego API Gemini.
- **LLM-as-a-judge** (`rag judge`): ocenia odpowiedzi z pliku wyników `rag eval --generate`,
  jedno wywołanie na odpowiedź, wynik w `<wyniki>.judge-seed<N>.jsonl` (format pliku ocen
  ręcznych + `model_version`, `seed`, tokeny). Sędzia kosztuje kredyty – nie uruchamiaj go sam,
  podaj użytkownikowi komendę.

## Komendy

```bash
make setup | pull | up | down          # środowisko
make check                             # smoke test (wymaga Ollamy i Qdranta)
make ingest [DATA=...] [ARGS=...]      # uv run rag ingest (domyślnie DATA_DIR=data/raw)
make ask Q="..." | make agent Q="..."  # uv run rag ask / agent
uv run python scripts/fetch_corpus.py  # pobranie korpusu do DATA_DIR
uv run python scripts/show_blocks.py [ścieżki] [--full]  # wynik parsowania, bez Ollamy i Qdranta
uv run python scripts/build_golden.py                    # interaktywne pisanie złotego zestawu
uv run python scripts/grade_answers.py <wyniki.json> [--summary]  # ręczna ocena odpowiedzi
make eval [ARGS=--generate|--agent]    # uv run rag eval (--agent: odpowiedzi z agenta)
make judge ARGS="<wyniki.json> [--seed N]"   # uv run rag judge – ocena odpowiedzi przez Gemini
make test                              # pytest, bez sieci – uruchamiaj po każdej zmianie
make lint                              # ruff check + ruff format --check
```

Przed zakończeniem pracy: `make lint && make test`. Jeśli zmieniasz retrieval, chunking albo prompt –
także `make eval` i porównaj z poprzednim wynikiem w `eval/results/`.

Przebieg ewaluacji, który zostaje w repozytorium (osobny katalog w `eval/runs/<etap>/`, gdzie
`<etap>` to `e1`, `e2` albo `e3`, np. `eval/runs/e1/first_version/`), ma obok wyników krótki `README.md` (wzór: `eval/runs/e1/first_version/README.md`): co sprawdza ten
przebieg, informacja, że ustawienia są w polu `config` pliku JSON, oraz środowisko – commit kodu,
wersja Ollamy, modele z kwantyzacją i digestem (`ollama list`), `OLLAMA_CONTEXT_LENGTH`, sprzęt
(rodzaj GPU – NVIDIA/CUDA, Apple Silicon albo sam CPU – oraz ilość VRAM i RAM, bez nazw modeli
CPU/GPU) i system. Repozytorium jest publiczne: nie wpisuj nazwy hosta, użytkownika, ścieżek
z katalogu domowego, adresów innych niż `localhost` ani kluczy. Przed przebiegiem
zacommituj kod i `golden.jsonl`, żeby commit jednoznacznie opisywał wersję.

## Konwencje

- Python 3.12, `uv` (zależności tylko przez `uv add`), typy w sygnaturach, docstring w każdym
  module i publicznej funkcji. Ruff (`line-length = 100`).
- Docstringi, komentarze i komunikaty dla użytkownika **po polsku**, ale terminy techniczne
  **po angielsku**: embedding, chunk, chunking, retrieval, reranking, bag of words, prompt, tool calling.
  Nie tłumacz ich („osadzenie”, „fragmentacja” – źle).
- Małe moduły o jednej odpowiedzialności; nowe techniki jako osobne funkcje włączane flagą/ustawieniem,
  a nie przepisanie istniejących.
- Nowe ustawienie = pole w `Settings` + wpis w `.env.example` z komentarzem + wiersz w tabeli
  ustawień w dokumencie etapu (`docs/e*.md`, ustawienia sędziego: `docs/evaluation.md`).
- Testy jednostkowe nie mogą wymagać sieci, Ollamy ani Qdranta (atrapy jak w `tests/generation/test_structured.py`,
  Qdrant `:memory:`).
- Błędy dla użytkownika: `RuntimeError`/`ValueError` z komunikatem „co się stało + jak naprawić”
  (CLI wypisuje je bez tracebacka).
- Commity małe i logiczne, opis po polsku lub angielsku, bez sekretów.

## Czego NIE robić

- **Nie uruchamiaj Ollamy w Dockerze** – na Macu brak dostępu do Metal (GPU). `docker-compose.yml`
  jest tylko dla Qdranta.
- **Nie dodawaj LangChaina, LlamaIndexa ani innych frameworków RAG/agentowych** – cały sens repo
  to jawny, zrozumiały kod. LLM i embeddingi wyłącznie przez SDK `openai` z `base_url`. Jedyny
  wyjątek to sędzia (`judge.py`): natywne `google-genai`, bo tylko tam `seed` jest
  udokumentowanym parametrem (powtarzalność ocen).
- **Nie instaluj niczego globalnie** (`pip install`, `brew install`, `npm -g`) bez pytania użytkownika.
- **Nie commituj** `.env`, kluczy API, `data/raw/*` (poza `manifest.json`/`.gitkeep`), `eval/results/*`, `.qdrant/`.
- Nie zmieniaj `EMBED_MODEL` w kodzie ani domyślnych wartości bez ponownego ingestu i aktualizacji dokumentacji.
- Nie ustawiaj domyślnie thinkingu (`LLM_REASONING_EFFORT`) na nic innego niż `none` – qwen3.5
  z thinkingiem odpowiada ~100× wolniej.
- Nie zakładaj, że `response_format` / `tool_choice` są respektowane przez każdy serwer.
- Nie wstawiaj do kodu twardych adresów usług (LLM, embeddingi, Qdrant), kluczy ani nazw modeli poza
  `config.py` / `.env`. Adresy źródeł korpusu mieszkają tylko w `scripts/fetch_corpus.py`.
