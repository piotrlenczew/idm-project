# Agent, który sam szuka (E3, `AGENT_MODE=autonomous`)

Pełny pomiar drugiego wariantu agenta (`rag eval --agent` z `AGENT_MODE=autonomous`) na tym samym
zestawie, indeksie, modelu i prompcie odpowiedzi co punkty odniesienia
[`eval/runs/e3/quote_fix/`](../quote_fix/README.md) (RAG) i
[`eval/runs/e3/agent/`](../agent/README.md) (agent ze startowym retrievalem, `assisted`).

Jak działa (`rag.agent.autonomous`, opis w [docs/e3-agent.md](../../../../docs/e3-agent.md#agent-który-sam-szuka-agent_modeautonomous)):
bez startowego retrievalu model dostaje samo pytanie i w do `AGENT_AUTONOMOUS_MAX_ROUNDS` (4)
rundach woła `search_docs`, `keyword_search`, `read_source` i `list_sources`. Odpowiedź końcowa
powstaje tym samym wywołaniem co w RAG (prompt z `quote_fix`), ze wszystkimi zebranymi fragmentami.

Ustawienia aplikacji są w polu `config` pliku JSON. Względem `eval/runs/e3/agent/` zmienia się
tylko `AGENT_MODE=autonomous` (i nowe pole `AGENT_AUTONOMOUS_MAX_ROUNDS=4`).

| plik | co zawiera |
|---|---|
| `20261221-222602_golden_docs_hybrid_rerank_agent-autonomous_qwen3.5-4b.json` | odpowiedzi i ślad agenta dla 110 pytań |
| `20261221-222602_golden_docs_hybrid_rerank_agent-autonomous_qwen3.5-4b.judge-seed0.jsonl` | oceny sędziego |

Pola wiersza jak w `eval/runs/e3/agent/`, plus `context_recall` – część oczekiwanych źródeł wśród
fragmentów, z których powstała odpowiedź. To jedyny recall, który dotyczy tego agenta: recall@k
i MRR w pliku liczy zwykły retrieval pytaniem, którego agent nie widzi.

Pięć pytań (`missing-semester/command-line-environment.md:easy-4`,
`missing-semester/debugging-profiling.md:multi-1`, `missing-semester/version-control.md:multi-1`,
`mit-6-0001/MIT6_0001F16_Lec5.pdf:easy-1`, `out_of_scope-3`) w pierwszym przebiegu skończyło się
błędem Ollamy („model runner has unexpectedly stopped” – system zabił proces modelu z braku
pamięci). Uruchomiono je ponownie (`--golden` z tymi pytaniami, ten sam commit, indeks i `config`);
ich wiersze zastąpiły wiersze z błędem, a średnie przeliczono. Wszystkie odpowiedzi powstały
w trybie `native` structured output.

## Wyniki względem agenta ze startowym retrievalem

| | assisted (`agent`) | autonomous |
|---|---|---|
| sędzia: poprawna / błędna / poprawna_odmowa | 94 / 6 / 10 | 90 / 10 / 10 |
| – Missing Semester (50) | 48 / 2 / – | 48 / 2 / – |
| – MIT 6.0001 (50) | 46 / 4 / – | 42 / 8 / – |
| context_recall (easy / multi) | 0.99 / 0.85 | 0.95 / 0.80 |
| context_recall (Missing Semester / MIT 6.0001) | 0.99 / 0.93 | 0.98 / 0.86 |
| wywołania narzędzi na pytanie | 1.44 | 2.44 |
| latencja odpowiedzi | 15.6 s | 17.0 s |

- **Cała strata jest na slajdach MIT 6.0001.** Na notatkach Missing Semester (długi tekst
  w Markdownie) oba warianty mają 48 poprawnych i podobny `context_recall`; na krótkich slajdach PDF
  zapytania pisane przez model trafiają gorzej niż retrieval całym pytaniem.
- **W 4 pytaniach agent nie znalazł żadnego oczekiwanego źródła** (`context_recall` = 0):
  `Lec10.pdf:easy-2`, `Lec11.pdf:easy-2`, `Lec11.pdf:easy-3`, `Lec5.pdf:easy-1`.
- **Rundy:** limit 4 rund wyczerpany w 20 pytaniach; 7 wywołań to dokładne powtórzenie
  poprzedniego (np. dwa razy `search_docs("lower-order terms ignored complexity")`), jedno błędne
  (`sources: ["MIT 6.0001"]` zamiast nazwy pliku – narzędzie odesłało do `list_sources`).
- **Pytania spoza materiałów:** wszystkie 10 odmów poprawnych, ale po średnio 3.9 wywołaniach.

### Zmienione oceny sędziego względem assisted (8 pytań)

- **Gorzej (6):**
  - przez wyszukiwanie agenta: `Lec10.pdf:easy-2` (nie znalazł slajdu, odmówił),
    `Lec8.pdf:multi-1` (bez slajdu z interfejsem listy), `Lec6.pdf:multi-1` (bez `p10` model uznał
    przypadek bazowy za odpowiednik kroku indukcyjnego);
  - `Lec3.pdf:easy-1` – odpowiedź ucięta na cudzysłowie (`s = "abcdefgh"`), błąd z E2, który reguła
    w prompcie tym razem nie zatrzymała;
  - szum generacji i sędziego: `Lec4.pdf:easy-1`, `Lec9.pdf:multi-1`.
- **Lepiej (2):** `Lec10.pdf:easy-3`, `Lec12.pdf:easy-2` – wcześniejsze błędy generacji, inna
  generacja, a nie zasługa narzędzi.

Nadal błędne we wszystkich trzech przebiegach (RAG, assisted, autonomous):
`command-line-environment.md:easy-4`, `command-line-environment.md:multi-1`, `Lec2.pdf:easy-2`;
w obu agentach `Lec1.pdf:multi-1` (slajd „TOPICS” całego kursu zamiast tematów wykładu).

## Ocena przez sędziego

Wszystkie 110 odpowiedzi ocenił LLM-as-a-judge (`rag judge`) jednym przebiegiem z `seed` 0
(`*.judge-seed0.jsonl`), tak jak w punktach odniesienia.

| co | wartość |
|---|---|
| commit kodu sędziego | `8ffb04f` (od kalibracji zmieniły się tylko importy po przeniesieniu do `rag.evaluation` w `2c3306c`) |
| model | `gemini-3.5-flash-lite` (`model_version` w każdej ocenie), Vertex AI, lokalizacja `global` |
| thinking | `minimal` (API nie zgłosiło tokenów thinkingu) |
| data | 21 grudnia 2026 |

## Środowisko

| co | wartość |
|---|---|
| commit kodu | `c9ffcc8` |
| Ollama | 0.40.15 |
| LLM | `qwen3.5:4b` (Q4_K_M), digest `d8b0f5e9760c` |
| embedding | `qwen3-embedding:0.6b` (Q8_0), digest `ac6da0dfba84` |
| reranker | `BAAI/bge-reranker-v2-m3-int8` (FastEmbed, ONNX Runtime, CPU) |
| okno kontekstu (`OLLAMA_CONTEXT_LENGTH`) | 8192 |
| sprzęt | GPU NVIDIA (CUDA) z 6 GB VRAM, 8 GB RAM i 8 rdzeni CPU dla WSL2 |
| system | Windows 11 + WSL2 (Ubuntu 24.04) |
| data | 21 grudnia 2026 |
