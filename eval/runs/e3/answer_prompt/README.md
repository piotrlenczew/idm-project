# Zmieniony prompt odpowiedzi (E3, wynik negatywny)

Próba naprawy błędów generacji promptem: pełny pomiar RAG (`rag eval --generate`) i agenta
(`rag eval --agent`) z innym promptem odpowiedzi (`SYSTEM_PROMPT` w `generate.py`, wspólny dla RAG
i odpowiedzi końcowej agenta). Retrieval, indeks i środowisko jak w punktach odniesienia
[`eval/runs/e3/quote_fix/`](../quote_fix/README.md) (RAG) i [`eval/runs/e3/agent/`](../agent/README.md) (agent).
**Zmiany nie przyjęto** – prompt wrócił do wersji z `eval/runs/e3/quote_fix/`.

Cel: błędy, w których odpowiedź jest już w kontekście, a model jej nie podaje – pisze, że
materiały czegoś „wprost nie podają” (`Lec10.pdf:easy-3`: tytuł slajdu „QUADRATIC COMPLEXITY”),
dokłada własne rozumowanie (`Lec12.pdf:easy-2`), odpowiada na inne pytanie (`Lec9.pdf:easy-1`)
albo pomija krok (`command-line-environment.md:easy-4`).

Testowany prompt względem `eval/runs/e3/quote_fix/`:
- nowa reguła: zacznij od bezpośredniej odpowiedzi (tak/nie, nazwa, wartość) z numerem fragmentu,
  potem szczegóły z fragmentów; odpowiadaj tylko na pytanie, bez własnego rozumowania;
- nowa reguła: odpowiedź może być w tytule slajdu, liście albo przykładzie kodu – jeśli fragmenty
  dotyczą pytania, odpowiadaj z nich;
- odmowa tylko wtedy, gdy żaden fragment nie dotyczy pytania, i bez omawiania fragmentów;
- numery w polu `citations`, nie w tekście odpowiedzi;
- przykłady w nawiasach zamiast w cudzysłowach (cudzysłów w przykładzie `"Yes [2]."` sprawił, że
  model owijał nim całą odpowiedź).

Ustawienia aplikacji są w polu `config` plików JSON (bez zmian względem punktów odniesienia; plik
RAG zawiera też pola `AGENT_*`, nieużywane w RAG).

| plik | co zawiera |
|---|---|
| `20261221-141021_golden_docs_hybrid_rerank_qwen3.5-4b.json` | RAG: retrieval i odpowiedzi dla 110 pytań |
| `20261221-141021_golden_docs_hybrid_rerank_qwen3.5-4b.judge-seed0.jsonl` | RAG: oceny sędziego |
| `20261221-145636_golden_docs_hybrid_rerank_agent_qwen3.5-4b.json` | agent: retrieval, odpowiedzi i ślad agenta |
| `20261221-145636_golden_docs_hybrid_rerank_agent_qwen3.5-4b.judge-seed0.jsonl` | agent: oceny sędziego |

Część pytań skończyła się błędem Ollamy („model runner has unexpectedly stopped” – system zabił
proces modelu z braku pamięci): w RAG `debugging-profiling.md:easy-1`, `shipping-code.md:easy-3`,
`Lec11.pdf:easy-2`, `Lec6.pdf:easy-2` (dwa razy), `out_of_scope-4`, w agencie `Lec10.pdf:easy-4` i
`Lec5.pdf:easy-3`. Uruchomiono je ponownie (`--golden` z tymi pytaniami, ten sam commit, indeks i
`config`); ich wiersze zastąpiły wiersze z błędem, a średnie przeliczono. Jedna odpowiedź agenta
(`Lec5.pdf:easy-2`) powstała w trybie `prompt` structured output (`native` się nie udał), reszta
w `native`.

## Przebieg

1. **Podzbiór 30 pytań**: 7 błędów generacji z `quote_fix` i `agent`, wszystkie 10 pytań spoza
   materiałów i 13 pytań poprawnych w obu przebiegach. Dwie wersje promptu; druga (z przykładem
   `"Yes [2]."`) według sędziego: RAG 6 → 3 błędne, agent 4 → 2 (3 naprawione, 1 nowa
   halucynacja na `out_of_scope-4`: „Pydantic is a popular Python package for creating
   command-line interfaces” z fragmentu o `typer`).
2. **Pełny pomiar** (ten katalog) po zamianie cudzysłowów w przykładach na nawiasy.

## Wyniki

| | RAG (`quote_fix`) | RAG, nowy prompt | agent (`agent`) | agent, nowy prompt |
|---|---|---|---|---|
| sędzia: poprawna / błędna / poprawna_odmowa | 89 / 11 / 10 | 89 / 11 / 10 | 94 / 6 / 10 | 93 / 7 / 10 |
| – easy (80) | 75 / 5 / – | 76 / 4 / – | 76 / 4 / – | 78 / 2 / – |
| – multi (20) | 14 / 6 / – | 13 / 7 / – | 18 / 2 / – | 15 / 5 / – |
| – out_of_scope (10) | – / – / 10 | – / – / 10 | – / – / 10 | – / – / 10 |
| refusal_ok | 1.00 | 0.98 | 0.99 | 0.99 |
| citation_hit | 0.96 | 0.95 | 0.96 | 0.97 |
| inline_cited | 0.91 | 0.95 | 0.91 | 0.95 |
| latencja odpowiedzi | 12.0 s | 13.3 s | 15.6 s | 18.9 s |

- **Retrieval jest identyczny** we wszystkich 110 pytaniach w obu trybach (recall@1/@3/@5
  0.770 / 0.920 / 0.950, MRR 0.913).
- **Prompt zmienia prawie wszystkie odpowiedzi:** identycznych jest 12 ze 110 (RAG) i 17 ze 110
  (agent). Średnia długość odpowiedzi się nie zmieniła.
- **`refusal_ok`** spada przez odpowiedzi, które odmawiają, ale omawiają i cytują fragmenty
  (`out_of_scope-10` w RAG, `out_of_scope-4` w agencie), oraz `Lec12.pdf:multi-1` w RAG
  (znaczniki w tekście, pusta lista `citations`). Sędzia ocenił wszystkie 10 odmów jako poprawne.

### Zmienione oceny sędziego (po 8 pytań w każdym trybie)

- **Naprawione – błędy, do których celował prompt:**
  - RAG: `command-line-environment.md:easy-4` (wszystkie kroki z `LocalForward`),
    `course-shell.md:easy-3`, `Lec10.pdf:easy-3` („quadratic”), `Lec9.pdf:easy-1`;
  - agent: `command-line-environment.md:easy-4`, `Lec10.pdf:easy-3`, `Lec12.pdf:easy-2`.
- **Zepsute przez prompt – krótka odpowiedź na początku pomija sedno:**
  - `command-line-environment.md:easy-1` (oba tryby) – zamiast „odłączenie i ponowne podłączenie
    sesji” tylko „They avoid the need to use `nohup`”;
  - `agentic-coding.md:multi-1` (agent) – odpowiedź tylko na drugą część pytania, bez definicji
    agentów;
  - `Lec4.pdf:easy-1` (RAG) – zniknęło słowo „abstraction”, czyli właściwa odpowiedź;
  - `Lec9.pdf:easy-3` (RAG) – boczna uwaga o getterach trafiła do bezpośredniej odpowiedzi
    („Dot notation and getters”).
- **Szum sędziego:** `Lec10.pdf:multi-1` i `Lec9.pdf:multi-1` (agent) oraz `Lec8.pdf:multi-1`
  (RAG) – treść praktycznie taka sama jak wcześniej, ocena inna.

Prawdopodobna przyczyna: reguła „zacznij od bezpośredniej odpowiedzi (tak/nie, nazwa, wartość)…
odpowiadaj tylko na pytanie” pasuje do pytań zamkniętych, ale przy pytaniach „dlaczego” i złożonych
model ściska odpowiedź do jednego krótkiego zdania i na nim kończy
(`command-line-environment.md:easy-1`, `agentic-coding.md:multi-1`). Zgadza się z tym podział na
typy pytań: na łatwych prompt lekko pomógł (RAG 75 → 76, agent 76 → 78), na złożonych zaszkodził
(RAG 14 → 13, agent 18 → 15, w tym dwa pytania, przy których sędzia zmienia zdanie). Naprawy dały
inne reguły: odmowa tylko bez pasującego fragmentu i „odpowiedź może być w tytule slajdu” usunęły
asekurację (`Lec10.pdf:easy-3`, `course-shell.md:easy-3`), zakaz własnego rozumowania –
`Lec12.pdf:easy-2`. To hipoteza z jednego przebiegu – nie sprawdzaliśmy jej osobnym pomiarem.

Wniosek: prompt naprawia błędy, dla których powstał, ale psuje podobną liczbę innych odpowiedzi
(bez szumu: RAG +4 / −3, agent +3 / −2) – zamienia jeden rodzaj błędu (asekuracja,
nadinterpretacja) na inny (zbyt skrótowa odpowiedź). Podzbiór zawyżył zysk, bo zawierał
naprawiane pytania, a nowe błędy pojawiły się w pytaniach spoza niego. Pozostałe błędy generacji
traktujemy jako ograniczenie modelu 4B.

## Ocena przez sędziego

Wszystkie odpowiedzi ocenił LLM-as-a-judge (`rag judge`) jednym przebiegiem z `seed` 0
(`*.judge-seed0.jsonl`), tak jak w punktach odniesienia.

| co | wartość |
|---|---|
| commit kodu sędziego | `8ffb04f` (bez zmian od kalibracji) |
| model | `gemini-3.5-flash-lite` (`model_version` w każdej ocenie), Vertex AI, lokalizacja `global` |
| thinking | `minimal` (API nie zgłosiło tokenów thinkingu) |
| data | 21 grudnia 2026 |

## Środowisko

| co | wartość |
|---|---|
| commit kodu | `43157d3` |
| Ollama | 0.40.15 |
| LLM | `qwen3.5:4b` (Q4_K_M), digest `d8b0f5e9760c` |
| embedding | `qwen3-embedding:0.6b` (Q8_0), digest `ac6da0dfba84` |
| reranker | `BAAI/bge-reranker-v2-m3-int8` (FastEmbed, ONNX Runtime, CPU) |
| okno kontekstu (`OLLAMA_CONTEXT_LENGTH`) | 8192 |
| sprzęt | GPU NVIDIA (CUDA) z 6 GB VRAM, 8 GB RAM i 8 rdzeni CPU dla WSL2 |
| system | Windows 11 + WSL2 (Ubuntu 24.04) |
| data | 21 grudnia 2026 |
