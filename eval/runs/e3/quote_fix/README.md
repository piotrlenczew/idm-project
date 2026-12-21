# Escapowanie cudzysłowów w odpowiedzi (punkt odniesienia dla E3)

Pełny pomiar systemu RAG po jednej zmianie względem przebiegu końcowego E2
([`eval/runs/e2/after_second_stage/`](../../e2/after_second_stage/README.md)): w prompcie systemowym
(`SYSTEM_PROMPT` w `generate.py`) doszła reguła

```
- The answer is a JSON string: write every double quote character inside it as \"
  (e.g. `raise ValueError(\"message\")`).
```

Zmiana naprawia błąd znaleziony w analizie błędów E2
([`error_analysis.md`](../../e2/after_second_stage/error_analysis.md), grupa D). W trybie structured
output `native` Ollama ogranicza dekodowanie gramatyką JSON. Gdy model przepisuje ze źródła kod
albo cytat i wpisze sam `"` zamiast `\"`, gramatyka traktuje go jako koniec pola `answer`.
Model domyka JSON polem `citations`, walidacja przechodzi, a odpowiedź zostaje ucięta bez
żadnego błędu. Potwierdził to surowy JSON dla trzech uciętych odpowiedzi z E2, np.
``{"answer": "The Python version specifier `~=2.1.0` means ","citations": [1]}``.

Ten przebieg jest punktem odniesienia dla agenta z E3: ten sam kod (oprócz agenta), ten sam
indeks i to samo środowisko.

Ustawienia aplikacji (modele, `TOP_K`, chunking, `RETRIEVAL`, `RERANK_MODEL`,
`FIX_PDF_LIGATURES`, temperature…) są w polu `config` pliku JSON. Indeks i `config` są te same
co w [`eval/runs/e2/after_second_stage/`](../../e2/after_second_stage/README.md).

| plik | co zawiera |
|---|---|
| `20261220-225135_golden_docs_hybrid_rerank_qwen3.5-4b.json` | retrieval i odpowiedzi (`--generate`) dla 110 pytań |
| `20261220-225135_golden_docs_hybrid_rerank_qwen3.5-4b.judge-seed0.jsonl` | oceny sędziego |

Pięć pytań (`missing-semester/course-shell.md:easy-5`, `missing-semester/shipping-code.md:easy-2`,
`mit-6-0001/MIT6_0001F16_Lec10.pdf:multi-1`, `mit-6-0001/MIT6_0001F16_Lec5.pdf:easy-3`,
`out_of_scope-5`) w pierwszym przebiegu skończyło się błędem Ollamy („model runner has
unexpectedly stopped”, jak w E2). Uruchomiono je ponownie (`--golden` z tymi pięcioma pytaniami,
ten sam commit, indeks i `config`). Ich wiersze zastąpiły wiersze z błędem, a średnie
przeliczono.

## Wyniki względem E2

| | E2 (`after_second_stage`) | ten przebieg |
|---|---|---|
| recall@1 / @3 / @5, MRR | 0.770 / 0.920 / 0.950 / 0.913 | 0.770 / 0.920 / 0.950 / 0.913 |
| refusal_ok | 1.0 | 1.0 |
| citation_hit | 0.95 | 0.96 |
| inline_cited | 0.70 | 0.91 |
| latencja odpowiedzi | 11.0 s | 12.0 s |
| ucięte odpowiedzi | 3 | 0 |
| sędzia: poprawna / błędna / poprawna_odmowa | 88 / 12 / 10 | 89 / 11 / 10 |

- **Retrieval jest identyczny** we wszystkich 110 pytaniach (te same chunki, kolejność i wyniki).
  Prompt wpływa tylko na generację.
- **Ucięć nie ma.** Wszystkie odpowiedzi poszły przez `native`, żadna nie kończy się w pół słowa
  i żadna nie ma widocznego `\"`. Trzy odpowiedzi ucięte w E2 są pełne
  (`shipping-code.md:easy-1`, `Lec7.pdf:multi-1`, `Lec1.pdf:multi-1`).
- **Zmiana promptu ruszyła prawie wszystkie odpowiedzi.** Identycznych jest 19 ze 110.
  Największy efekt uboczny to wzrost `inline_cited` z 0.70 do 0.91: model częściej wstawia
  znaczniki `[n]` w tekst.
- **Oceny sędziego zmieniły się w 7 pytaniach.** Na plus: dwie odpowiedzi wcześniej ucięte
  (`shipping-code.md:easy-1`, `Lec7.pdf:multi-1`), `Lec4.pdf:easy-1` (odpowiedź nazywa teraz
  abstrakcję) i `Lec8.pdf:multi-1`. W tym ostatnim sędzia był pobłażliwy: dla listy odpowiedź dalej
  nie podaje reprezentacji ani operacji ze wzorca. Na minus: `command-line-environment.md:easy-4`
  (odpowiedź pomija `LocalForward` w `~/.ssh/config`), `course-shell.md:easy-3` (odpowiedź sama
  sobie przeczy) i `Lec10.pdf:multi-1`. W tym ostatnim treść jest praktycznie taka sama jak w E2
  i sędzia zmienił ocenę z błędnym uzasadnieniem. Różnice rzędu 1–2 pytań mieszczą się w szumie
  modelu i sędziego.

## Ocena przez sędziego

Wszystkie 110 odpowiedzi ocenił LLM-as-a-judge (`rag judge`) jednym przebiegiem z `seed` 0
(`*.judge-seed0.jsonl`), tak jak w E2.

| co | wartość |
|---|---|
| commit kodu sędziego | `8ffb04f` (bez zmian od kalibracji) |
| model | `gemini-3.5-flash-lite` (`model_version` w każdej ocenie), Vertex AI, lokalizacja `global` |
| thinking | `minimal` (API nie zgłosiło tokenów thinkingu) |
| data | 20 grudnia 2026 |

## Środowisko

| co | wartość |
|---|---|
| commit kodu | `788eb24` |
| Ollama | 0.40.15 |
| LLM | `qwen3.5:4b` (Q4_K_M), digest `d8b0f5e9760c` |
| embedding | `qwen3-embedding:0.6b` (Q8_0), digest `ac6da0dfba84` |
| reranker | `BAAI/bge-reranker-v2-m3-int8` (FastEmbed, ONNX Runtime, CPU) |
| okno kontekstu (`OLLAMA_CONTEXT_LENGTH`) | 8192 |
| sprzęt | GPU NVIDIA (CUDA) z 6 GB VRAM, 8 GB RAM i 8 rdzeni CPU dla WSL2 |
| system | Windows 11 + WSL2 (Ubuntu 24.04) |
| data | 20 grudnia 2026 |
