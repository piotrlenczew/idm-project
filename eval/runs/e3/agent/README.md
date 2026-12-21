# Agent z tool callingiem (E3)

Pełny pomiar agenta (`rag eval --agent`) na tym samym zestawie, indeksie i środowisku co punkt
odniesienia [`eval/runs/e3/quote_fix/`](../quote_fix/README.md) (system RAG po E2 z poprawką cudzysłowów).

Jak działa agent (`agent.py`):
1. **Startowy retrieval** – ten sam co w RAG: pytanie, hybrid + reranking, top `TOP_K` (4).
2. **Pętla narzędzi** – model widzi pytanie i fragmenty [1]–[4] i albo odpowiada „DONE”, albo
   woła narzędzia:
   - `search_docs(query)` – osobne wyszukiwanie części pytania, której fragmenty nie pokrywają
     (top `AGENT_SEARCH_K`),
   - `read_next(n)` – następny chunk po fragmencie [n] w tym samym pliku (`chunk_index` + 1,
     czyli dalszy ciąg sekcji albo następny slajd).
3. **Odpowiedź końcowa** – osobne wywołanie, takie samo jak w RAG (niezmieniony prompt,
   structured output `Answer`), ze wszystkimi zebranymi fragmentami. Gdy model od razu kończy,
   odpowiedź dostaje dokładnie ten sam kontekst co RAG.

Narzędzia odpowiadają grupom B (pytania złożone) i C (odpowiedź w sąsiednim chunku) z analizy
błędów E2 ([`error_analysis.md`](../../e2/after_second_stage/error_analysis.md)).

Ustawienia aplikacji są w polu `config` pliku JSON. Względem `eval/runs/e3/quote_fix/` doszły tylko
limity agenta: `AGENT_MAX_ROUNDS=2`, `AGENT_MAX_FRAGMENTS=10`, `AGENT_SEARCH_K=3`,
`AGENT_LOOP_MAX_TOKENS=128`.

| plik | co zawiera |
|---|---|
| `20261221-013706_golden_docs_hybrid_rerank_agent_qwen3.5-4b.json` | retrieval, odpowiedzi i ślad agenta dla 110 pytań |
| `20261221-013706_golden_docs_hybrid_rerank_agent_qwen3.5-4b.judge-seed0.jsonl` | oceny sędziego |

Wiersz pytania ma oprócz pól z RAG: `tool_calls` (wywołania narzędzi przez model), `fragments`
(fragmenty w kontekście odpowiedzi), `context` (te fragmenty w kolejności numerów) i
`agent_steps` (ślad wywołań). Metryki retrievalu (recall@k, MRR) dotyczą startowego retrievalu.

Sześć pytań (`missing-semester/command-line-environment.md:easy-5`,
`missing-semester/development-environment.md:easy-3`, `mit-6-0001/MIT6_0001F16_Lec1.pdf:multi-1`,
`mit-6-0001/MIT6_0001F16_Lec2.pdf:easy-2`, `mit-6-0001/MIT6_0001F16_Lec6.pdf:easy-4`,
`out_of_scope-5`) w pierwszym przebiegu skończyło się błędem Ollamy („model runner has
unexpectedly stopped”). Uruchomiono je ponownie (`--golden` z tymi sześcioma pytaniami, ten sam
commit, indeks i `config`). Ich wiersze zastąpiły wiersze z błędem, a średnie przeliczono.

## Wyniki względem RAG

| | RAG (`quote_fix`) | agent |
|---|---|---|
| recall@1 / @3 / @5, MRR | 0.770 / 0.920 / 0.950 / 0.913 | to samo (startowy retrieval) |
| refusal_ok | 1.00 | 0.99 |
| citation_hit | 0.96 | 0.96 |
| inline_cited | 0.91 | 0.91 |
| latencja odpowiedzi | 12.0 s | 15.6 s |
| fragmenty w kontekście odpowiedzi | 4 | 5.4 (4–9) |
| sędzia: poprawna / błędna / poprawna_odmowa | 89 / 11 / 10 | 94 / 6 / 10 |
| – easy (80) | 75 / 5 / – | 76 / 4 / – |
| – multi (20) | 14 / 6 / – | 18 / 2 / – |
| – out_of_scope (10) | – / – / 10 | – / – / 10 |

- **Startowy retrieval jest identyczny** we wszystkich 110 pytaniach, więc różnice wynikają tylko
  z wywołań narzędzi i z tego, że odpowiedź powstaje z większego kontekstu.
- **Model prawie zawsze woła narzędzie.** Bez wywołania kończy 2 pytania, z jednym 58, z dwoma 50
  (limit rund zatrzymał pętlę w 50 pytaniach). Łącznie 84 × `search_docs` i 74 × `read_next`,
  żadnego błędnego wywołania. W 22 pytaniach narzędzia zwróciły tylko fragmenty już widziane.
  Na pytaniach spoza materiałów agent zawsze zużywa obie rundy (latencja 20.5 s), na łatwych
  14.4 s, na złożonych 18.2 s.
- **`refusal_ok` 0.99** to jedno pytanie (`out_of_scope-4`): odpowiedź mówi, że materiały nie
  opisują pydantic, ale cytuje fragment o `typer`, więc metryka liczy ją jako odpowiedź. Sędzia
  ocenił ją jako poprawną odmowę.
- **Identycznych odpowiedzi jest 44 ze 110** (dłuższy kontekst zmienia też odpowiedzi, przy których
  narzędzia nic nie dodały).

### Zmienione oceny sędziego (9 pytań)

- **Naprawione przez narzędzia (3):**
  - `command-line-environment.md:multi-2` – `search_docs` znalazł `&&` i `||` (reakcja powłoki na
    kod wyjścia);
  - `development-environment.md:multi-1` – `read_next` doczytał komendy Vima z drugiego chunka
    sekcji `#Putting it all together`;
  - `Lec2.pdf:multi-1` – `search_docs` znalazł slajd z pętlą `for` (`print(n)`).
- **Szum sędziego (2):** `Lec10.pdf:multi-1` i `Lec9.pdf:multi-1` – treść odpowiedzi jest
  praktycznie taka sama jak w RAG, a ocena zmieniła się z błędnej na poprawną.
- **Lepsza odpowiedź bez nowego fragmentu (2):** `course-shell.md:easy-3` i `Lec9.pdf:easy-1`
  odpowiadają teraz wprost, ale cytują tylko startowe fragmenty [1]–[4] – zmiana wynika z innej
  generacji przy dłuższym kontekście, a nie z tego, co znalazły narzędzia.
- **Gorzej (2):**
  - `Lec1.pdf:multi-1` – przez narzędzie: `search_docs("MIT 6.0001 Lecture 1 topics covered")`
    znalazł slajd „TOPICS” z tematami całego kursu (`Lec1.pdf#p8`), a model wziął go za tematy
    wykładu (wzorzec to slajd „TODAY”);
  - `Lec12.pdf:easy-2` – nie przez nowy fragment: model zbudował sprzeczną odpowiedź ze zdania
    „SORT + O(log n) < O(n) … NEVER TRUE” ze startowego fragmentu [1].

Wniosek: narzędzia działają w przypadkach, dla których powstały (3 z 7 pytań z grup B i C), raz
szkodzą (`Lec1.pdf:multi-1`), a reszta zmian to szum generacji i sędziego. Koszt to ok. 30%
dłuższa odpowiedź.

Nadal błędne w obu przebiegach: `command-line-environment.md:easy-4` (pominięte `LocalForward`),
`command-line-environment.md:multi-1` (agent znalazł sekcję ćwiczeń, ale model zacytował
ćwiczenie z innego wykładu), `Lec10.pdf:easy-3`, `Lec2.pdf:easy-2` – błędy generacji.

## Ocena przez sędziego

Wszystkie 110 odpowiedzi ocenił LLM-as-a-judge (`rag judge`) jednym przebiegiem z `seed` 0
(`*.judge-seed0.jsonl`), tak jak w `eval/runs/e3/quote_fix/`.

| co | wartość |
|---|---|
| commit kodu sędziego | `8ffb04f` (bez zmian od kalibracji) |
| model | `gemini-3.5-flash-lite` (`model_version` w każdej ocenie), Vertex AI, lokalizacja `global` |
| thinking | `minimal` (API nie zgłosiło tokenów thinkingu) |
| data | 21 grudnia 2026 |

## Środowisko

| co | wartość |
|---|---|
| commit kodu | `dc07ad2` |
| Ollama | 0.40.15 |
| LLM | `qwen3.5:4b` (Q4_K_M), digest `d8b0f5e9760c` |
| embedding | `qwen3-embedding:0.6b` (Q8_0), digest `ac6da0dfba84` |
| reranker | `BAAI/bge-reranker-v2-m3-int8` (FastEmbed, ONNX Runtime, CPU) |
| okno kontekstu (`OLLAMA_CONTEXT_LENGTH`) | 8192 |
| sprzęt | GPU NVIDIA (CUDA) z 6 GB VRAM, 8 GB RAM i 8 rdzeni CPU dla WSL2 |
| system | Windows 11 + WSL2 (Ubuntu 24.04) |
| data | 21 grudnia 2026 |
