# Analiza błędów po poprawkach (E2)

Przebieg: `20261207-173146_golden_docs_hybrid_rerank_qwen3.5-4b.json`. Konfiguracja:
- embedding `qwen3-embedding:0.6b`, chunking `recursive` 600/100;
- `RETRIEVAL=hybrid`, reranking `BAAI/bge-reranker-v2-m3-int8` na 20 kandydatach, `FIX_PDF_LIGATURES=true`;
- `TOP_K=4`, w wynikach zapisano top 5.

Oceny odpowiedzi pochodzą od sędziego (`*.judge-seed0.jsonl`). Wcześniejsza analiza tego typu
dla E1: [`eval/runs/e1/first_version/retrieval_misses.md`](../../e1/first_version/retrieval_misses.md).

**Które przypadki analizujemy** (pytania z materiałów, bez `out_of_scope` – tam wszystkie 10 odmów
jest poprawnych):
- **brak źródła w kontekście** – któregoś oczekiwanego źródła nie ma w top 4, czyli w tym, co
  widzi model (10 pytań),
- **źródło nie na [1]** – wszystkie oczekiwane źródła są w top 4, ale pierwszy chunk pochodzi
  skądinąd (12 pytań),
- **błędna odpowiedź** – sędzia ocenił odpowiedź jako `błędna` (12 pytań).

Zbiory się pokrywają (6 pytań z brakującym źródłem albo źródłem nie na [1] ma też błędną
odpowiedź), więc przypadków jest 28. Gdzie problemy się pokrywają, przypadek jest opisany raz,
łącznie. Dla porównania z E1: według kryterium z E1 (`mrr < 1` albo `recall@5 < 1`) błędów
retrievalu jest teraz 21 zamiast 36.

**Grupy** (każdy przypadek ma jedną grupę główną; czynniki poboczne są w nawiasie):
- **A. Nie są to prawdziwe błędy** – odpowiedź jest w kontekście z innej kopii tej samej
  informacji (slajd RECAP, kolejny slajd z tym samym kodem) albo `source_ids` w złotym zestawie
  wskazuje niewłaściwy fragment. Cierpią tylko metryki.
- **B. Pytania złożone** – pytanie ma dwie części (albo dwa kroki), a jedno zapytanie trafia
  w pierwszą; druga część nie ma miejsca w kontekście.
- **C. Odpowiedź w sąsiednim chunku** – trafiony jest właściwy blok albo slajd, ale potrzebna
  informacja jest w jego dalszym chunku albo na następnym slajdzie, którego nie ma w kontekście.
- **D. Ucięcie odpowiedzi na `"`** – retrieval jest dobry, ale odpowiedź urywa się w miejscu, gdzie
  w źródle stoi cudzysłów (błąd structured output, opis niżej).
- **E. Model źle czyta dobry kontekst** – oczekiwane źródło jest na [1], a odpowiedź i tak jest zła.
- **F. Słabsza kolejność bez wpływu na odpowiedź** – oczekiwane źródło jest w kontekście na
  [2]–[4], odpowiedź jest poprawna; traci tylko MRR.

Pozycje [n] to kolejność po rerankingu (model widzi [1]–[4]). Wyniki przy chunkach to wyniki
rerankera (nieznormalizowane, porównywalne tylko w obrębie jednego pytania).

## Podsumowanie

| grupa | liczba | błędne odpowiedzi | przypadki | gdzie leży problem |
|---|---|---|---|---|
| A. Nie są to prawdziwe błędy | 7 | 0 | 2, 3, 12, 14, 18, 21, 22 | złoty zestaw |
| B. Pytania złożone | 4 | 2 | 4, 8, 11, 15 | retrieval (jedno zapytanie na dwie części) |
| C. Odpowiedź w sąsiednim chunku | 3 | 3 | 5, 6, 26 | retrieval (chunking, składanie kontekstu) |
| D. Ucięcie odpowiedzi na `"` | 2 | 2 | 7, 23 (+ poboczne 8) | generacja (structured output) |
| E. Model źle czyta dobry kontekst | 5 | 5 | 10, 13, 17, 27, 28 | generacja |
| F. Słabsza kolejność bez wpływu na odpowiedź | 7 | 0 | 1, 9, 16, 19, 20, 24, 25 | ranking (tylko MRR) |
| **razem** | **28** | **12** | | |

**Retrieval przestał być głównym problemem.** Z 12 błędnych odpowiedzi 7 psuje generacja (D, E),
a 5 retrieval (B, C). Przypadki bez oczekiwanego źródła w kontekście, w których odpowiedź mimo to
jest poprawna (2, 11, 12, 21), to duplikaty, błąd etykiety albo pytanie, na które model
odpowiedział z innych fragmentów.

### Czynniki, które powtarzają się w wielu przypadkach

- **Brakujący fragment na [5], tuż za `TOP_K=4`** – w 3 błędnych odpowiedziach potrzebna
  informacja była w top 5, ale nie w kontekście: 6 (drugi chunk `#Putting it all together`),
  10 (slajd `Lec10#p34` z analizą złożoności), 15 (slajd `Lec2#p18` z pętlą `for`).
- **Reranking wypchnął z kontekstu fragment, który w E1 był w nim** – 10 (`Lec10#p34` z [1] na
  [5]), 12 (`Lec11#p5` z [4] poza top 5, ale wyżej są lepsze kopie), 28 (`Lec8#p9` z [3] poza
  top 5). Dwa z nich (10, 28) to regresje odpowiedzi względem E1.
- **Ucięcie odpowiedzi na `"`** – 3 odpowiedzi (7, 8, 23), we wszystkich dokładnie przed
  cudzysłowem z cytowanego fragmentu; przypadek 7 ucina się identycznie w E1.
- **Odpowiedź w tytule slajdu** – 10 i 17: odpowiedź to nagłówek slajdu („QUADRATIC COMPLEXITY”,
  „…with ABSTRACTION”), a model szuka jej w punktach pod nim.
- **Nakładające się chunki jednego slajdu** zajmują dwa miejsca w kontekście (28).
- **Krótkie slajdy prawie bez treści** na [1] – definicja „RECURSION” (97 znaków, 19) i lista haseł
  „LAST TIME” (25). Puste nagłówki Markdown, front matter i strona licencyjna OCW z E1 zniknęły
  (poprawka `chunk_cleanup`).
- **Resztki zepsutych ligatur** – w całym korpusie zostało ok. 15 słów na 13 stronach PDF:
  `0` zamiast „ti” w Lec6 („dic0onary”, „func0on”, „itera0ve”, „computa0on”), którego naprawa nie
  obsługuje (cyfry nie są kandydatami na ligaturę), oraz `!`, który naprawa zamienia tylko wtedy,
  gdy poprawione słowo jest w słowniku korpusu („Addi!on”, „sequen!al”, „asympto!c”, „!mer”).
  Przypadki 9 i 19.
- **Sekcje ćwiczeń o nazwach jak sekcje wykładu** – `#Return Codes` (ćwiczenia) przed
  `#Return codes` (wykład) w przypadku 5.
- **Niekonsekwencja sędziego** – przepuścił niepełne odpowiedzi 8 (złe tematy wykładu i ucięty
  przykład) i 11 (dwie z czterech klas złożoności), a był surowy przy 17 i 28 (odpowiedzi
  graniczne) i częściowo przy 6. Różnice rzędu 1–2 pytań między przebiegami mieszczą się w tym
  szumie.

### Błąd D: ucięcie odpowiedzi na `"`

W trybie `native` (`structured.py`) Ollama ogranicza dekodowanie gramatyką ze schematu `Answer`,
więc model musi zwrócić `{"answer": "…", "citations": […]}`. Cudzysłów w treści stringu JSON
trzeba zapisać jako `\"`. Hipoteza: kiedy model przepisuje ze źródła kod albo cytat w cudzysłowie,
czasem pisze sam `"`. Gramatyka go przepuszcza (w środku stringu `"` jest dozwolony – kończy
string), pole `answer` się zamyka, model domyka JSON polem `citations`, a Pydantic przyjmuje
poprawny JSON. Nie ma błędu, więc nie ma też przejścia do trybu `prompt` – zostaje ucięta
odpowiedź.

Za hipotezą przemawia to, że wszystkie trzy ucięte odpowiedzi kończą się dokładnie przed `"`
w źródle (`means ` → `"any version…"`, `ValueError(` → `"something is wrong")`, `3+` → `"hi"`),
w miejscach, gdzie odpowiedź nie mogłaby się skończyć naturalnie, a mimo to mają listę `citations`.
Dwie inne odpowiedzi w E2 zawierają `"` i nie są ucięte – model nie myli się zawsze.

**Hipoteza jest potwierdzona.** Wyniki zapisują odpowiedź po sparsowaniu, więc sprawdziliśmy
surowy JSON (`response.choices[0].message.content` dla tego samego wywołania co
w `answer_question`). We wszystkich trzech przypadkach string zamyka się na cytowanym `"`, np.
``{"answer": "The Python version specifier `~=2.1.0` means ","citations": [1]}``. Poprawka
(reguła o escapowaniu `"` w prompcie) i jej pomiar: [`eval/runs/e3/quote_fix/`](../../e3/quote_fix/README.md).

### Co z tego wynika dla E3

Decyzja: przed agentem naprawiamy tylko błąd D, bo to błąd, a nie technika. Poprawka i nowy
przebieg są w [`eval/runs/e3/quote_fix/`](../../e3/quote_fix/README.md) i to on jest punktem odniesienia dla E3.
Pozostałe poprawki robimy w ramach E3 (B i C przez narzędzia agenta). Złotego zestawu (A),
resztek ligatur (F) ani nakładania się chunków nie zmieniamy. Agent korzysta z tego samego
`retrieve()` (narzędzie `search_docs`), więc zmiana wspólnego kodu (retrieval, `structured.py`)
zmienia też system bazowy – wtedy przebieg RAG trzeba powtórzyć na tym samym commicie co agenta,
żeby różnica E3 − E2 wynikała tylko z agenta.

Kolejność według liczby błędnych odpowiedzi, które zmiana może naprawić:

1. **Ucięcie na `"`** (D – 2 błędne + 1 nieukarana): **zrobione** w
   [`eval/runs/e3/quote_fix/`](../../e3/quote_fix/README.md) regułą o escapowaniu `"` w prompcie. Ta sama
   reguła dotyczy agenta, jeśli jego odpowiedź końcowa (z numerami cytowań, potrzebnymi do
   `citation_hit`) pójdzie przez structured output albo narzędzie z argumentami w JSON-ie.
2. **Reguły czytania kontekstu w prompcie agenta** (E – 5): najpierw odpowiedz wprost (tak/nie,
   nazwa pojęcia), tytuł slajdu też jest treścią. Przypadki 13, 27 i 28 mogą być ograniczeniem
   samego modelu 4B.
3. **Dalszy ciąg trafionego źródła** (C – 3, a także 10 i 15, w których brakujący fragment był na
   [5]): narzędzie `read_source(source_id)` z planu E3 albo parametr `k` w `search_docs`. Jeśli
   model 4B nie będzie go używał, rozwiązaniem awaryjnym jest dołączanie następnego chunka tego
   samego bloku (albo następnego slajdu) do wyników `search_docs`.
4. **Kilka wyszukiwań na pytanie złożone** (B – 2 błędne + 2 niepełne): wprost zadanie agenta.
   Pytania dwuetapowe (11) wymagają pętli – drugie zapytanie zależy od odpowiedzi na pierwsze.
   Osobny query rewriting (parafraza, HyDE) w potoku RAG nie ma tu sensu: parafraza nie jest już
   przyczyną żadnej błędnej odpowiedzi poza drugimi częściami pytań złożonych (4, 8).
5. **Kolejność** (F): bez wpływu na odpowiedzi, niski priorytet. Resztki ligatur (`0` w Lec6) to
   zmiana normalizacji – według AGENTS.md wymaga zgody.
6. **Złoty zestaw** (do decyzji, niczego nie zmieniałem): w przypadku 2 `source_ids` wskazuje
   `#Use cases` zamiast wstępu wykładu (jak w E1); przy duplikatach (12, 21) można dopuścić kilka
   równoważnych źródeł; w przypadku 28 odpowiedź „class variables are shared” też jest prawdziwa
   w Pythonie, a wzorzec mówi o atrybutach proceduralnych.

Nie wiadomo, czy brakujące źródła z grupy B (np. `#Aliases and Dotfiles` w przypadku 4) są
w ogóle wśród 20 kandydatów rerankingu – wyniki zapisują tylko top 5.

Klasyfikacja jest ręczna i w kilku przypadkach graniczna (8 – B czy D; 10 – E czy C; 17 i 28 – E
czy surowość sędziego); uzasadnienie przy każdym przypadku pokazuje, dlaczego wybrałem tę grupę.

## Przypadki

### 1. `missing-semester/agentic-coding.md:easy-4`

recall@1/3/5 = 0 / 0 / 1, MRR 0,25; sędzia: poprawna (E1: poprawna)

**Pytanie:** What does the lecture recommend doing about the risk of AI tools making mistakes in
code?

**Oczekiwane źródło:** `#What to watch out for` (trafione na [4]).

**Wyżej:** [1] `beyond-code.md#AI etiquette` (2. chunk) – użycie AI przy pisaniu notatek i zasady
zespołów dotyczące AI (wynik 0,95, oczekiwany −0,48); [2] `code-quality.md#Learning regex` – LLM
pomaga generować regexy; [3] `debugging-profiling.md#AI for Debugging` – „LLMs can hallucinate…
Always verify suggestions with actual debugging tools”.

**Grupa:** F – rozpraszacz tematyczny (+ częściowy duplikat na [3]).

**Uzasadnienie:** [3] zawiera podobną radę (weryfikuj sugestie AI), ale o debugowaniu, a nie
o kodzie pisanym przez AI. [1] mówi o AI tylko ogólnie, a mimo to reranker ocenił go wyraźnie
najwyżej. Odpowiedź korzysta z [2]–[4] i jest poprawna.

### 2. `missing-semester/agentic-coding.md:multi-1`

recall@1/3/5 = 0 / 0,5 / 0,5, MRR 0,5; sędzia: poprawna (E1: poprawna)

**Pytanie:** What are coding agents, and which of their capabilities does the lecture suggest
practicing on an unfamiliar codebase?

**Oczekiwane źródła:** `#Use cases` (nie ma w top 5), `#Exercises` (trafione na [2]).

**Wyżej:** [1] wstęp wykładu `agentic-coding.md` (front matter + definicja „Coding agents are
conversational AI models with access to tools…”).

**Grupa:** A – błąd etykiety w złotym zestawie (ten sam co w przypadku 1 z E1).

**Uzasadnienie:** definicja z odpowiedzi wzorcowej jest we wstępie wykładu, a nie w `#Use cases`
(lista zastosowań). Retrieval jest lepszy niż w E1: definicja na [1], ćwiczenie na [2]; odpowiedź
cytuje oba i jest poprawna.

### 3. `missing-semester/code-quality.md:multi-1`

recall@1/3/5 = 0 / 0,5 / 1, MRR 0,5; sędzia: poprawna (E1: poprawna)

**Pytanie:** How can regular expressions be used when running tests, and what kinds of tests does
the lecture distinguish by granularity?

**Oczekiwane źródła:** `#Regular expressions` (trafione na [2] i [5]), `#Testing` (trafione na [4]).

**Wyżej:** [1] wstęp wykładu `code-quality.md` – „regular expressions… applications in code
quality (e.g., for running a subset of tests that match a pattern)”.

**Grupa:** A – duplikat (częściowy).

**Uzasadnienie:** [1] zawiera tę samą informację (regex wybiera podzbiór testów), tylko bez
przykładu `go test -run`, który jest w [2]. Oba źródła są w kontekście, odpowiedź jest pełna.

### 4. `missing-semester/command-line-environment.md:multi-1`

recall@1/3/5 = 0,5 / 0,5 / 0,5, MRR 1; sędzia: **błędna** (E1: błędna)

**Pytanie:** How does shell scripting differ from most programming languages, and how do the
lecture's exercises suggest making your shell environment customized and reproducible across
machines?

**Oczekiwane źródła:** wstęp wykładu `command-line-environment.md` (trafiony na [1] i [5]),
`#Aliases and Dotfiles` (nie ma w top 5).

**Kontekst:** [2] `#The Command Line Interface` – funkcja w Pythonie vs skrypt shella; [3], [4]
`course-shell.md#The shell language (bash)` – bash jako pełny język, „gotchas”.

**Odpowiedź:** pierwsza część poprawna; druga – „The provided materials do not cover how to make
your shell environment customized and reproducible across machines”.

**Grupa:** B – pytanie złożone (+ parafraza w drugiej części).

**Uzasadnienie:** wszystkie cztery miejsca w kontekście dotyczą pierwszej części pytania (shell
vs języki programowania). W E1 wypychały ją puste nagłówki i front matter – teraz robi to
prawdziwa treść o tej samej części. Druga część to parafraza: pytanie mówi „customized and
reproducible across machines”, ćwiczenia – „alias”, „dotfiles”, „install your dotfiles quickly…
on a new machine”. Model zachował się poprawnie wobec kontekstu (uczciwa częściowa odmowa), ale
odpowiedź jest niepełna.

### 5. `missing-semester/command-line-environment.md:multi-2`

recall@1/3/5 = 0 / 1 / 1, MRR 0,5; sędzia: **błędna** (E1: błędna)

**Pytanie:** How does a command-line program report errors, both in its output streams and in its
exit status, and how can the shell react to them?

**Oczekiwane źródła:** `#Streams` (trafione na [2] – akapit o stderr), `#Return codes` (trafione na
[3] – 1. chunk sekcji).

**Wyżej:** [1] `#Return Codes` – sekcja ćwiczeń o tej samej nazwie (inna wielkość litery):
skrypt, który uruchamia polecenie do błędu i zapisuje jego stdout i stderr.

**Odpowiedź:** stderr, kod wyjścia 0 / niezerowy, `exit NUM`, `$?`; brak `&&`, `||`, `if`
i `while`.

**Grupa:** C – odpowiedź w sąsiednim chunku (+ sekcja ćwiczeń o nazwie jak sekcja wykładu).

**Uzasadnienie:** chunk [3] to znaki 0–486 sekcji `#Return codes`; kończy się zaraz po zdaniu
o `$?` (znak 482), a zdanie „The shell has boolean operators `&&` and `||`…” zaczyna się od znaku
521, w następnym chunku, którego nie ma w top 5. Model odpowiedział dokładnie na to, co dostał –
zabrakło trzeciej części odpowiedzi. Oba oczekiwane źródła są w kontekście, więc metryki
retrievalu tego nie widzą.

### 6. `missing-semester/development-environment.md:multi-1`

recall@1/3/5 = 0,5 / 1 / 1, MRR 1; sędzia: **błędna** (E1: błędna)

**Pytanie:** What is a key limitation of AI autocomplete, and how does the fizz buzz example use Vim
to fix code that is not at the cursor, e.g., the missing call to `main`?

**Oczekiwane źródła:** `#Autocomplete` (trafione na [1]), `#Putting it all together` (1. chunk na
[3], 2. chunk na [5]).

**Kontekst:** [2] `#Inline chat` – „differs from autocomplete, which only completes code beyond the
cursor”; [4] `agentic-coding.md#Exercises`.

**Odpowiedź:** ograniczenie autocomplete poprawnie (z [2]), ale „The fizz buzz example uses inline
chat (not explicitly mentioned as Vim in the text…)”.

**Grupa:** C – odpowiedź w sąsiednim chunku (+ `TOP_K`: brakujący chunk na [5]).

**Uzasadnienie:** poprawki retrievalu usunęły problem z E1 (wtedy sekcji z „fizz buzz” nie było
w top 5, teraz jest w kontekście), ale tylko jej 1. chunk: kod `fizz_buzz` i zdanie „We use the following sequence of commands to fix the
issues, beginning in Normal mode:”. Lista komend Vima (`G`, `o`, `if __name__ == "__main__":
main()`, `<ESC>`) zaczyna się od znaku 427, w 2. chunku na [5]. Model, nie mając komend, dopasował
fizz buzz do inline chat z [2]. Sędzia zarzucił też sprzeczność w pierwszej części, ale
sformułowanie z [2] („only completes code beyond the cursor”) znaczy to samo co wzorzec – o ocenie
decyduje brak komend Vima.

### 7. `missing-semester/shipping-code.md:easy-1`

recall@1/3/5 = 1 / 1 / 1, MRR 1; sędzia: **błędna** (E1: błędna)

**Pytanie:** What does the Python version specifier `~=2.1.0` mean?

**Oczekiwane źródło:** `#Releases & Versioning` (trafione na [1], [2] i [3]).

**Kontekst:** [1] zawiera dosłowną odpowiedź: „`~=2.1.0` means "any version that is compatible
with 2.1.0", which translates to `>=2.1.0` and `<2.2.0`”.

**Odpowiedź:** „The Python version specifier `~=2.1.0` means ” – i nic więcej (`citations` = [1]).

**Grupa:** D – ucięcie odpowiedzi na `"`.

**Uzasadnienie:** retrieval jest idealny. Odpowiedź urywa się dokładnie przed cudzysłowem, którym
w [1] zaczyna się cytowana definicja – zgodnie z mechanizmem z sekcji „Błąd D”. W E1 to pytanie
ucięło się identycznie, przy innym kontekście, więc błąd jest powtarzalny.

### 8. `mit-6-0001/MIT6_0001F16_Lec1.pdf:multi-1`

recall@1/3/5 = 0,5 / 0,5 / 0,5, MRR 1; sędzia: poprawna (E1: błędna)

**Pytanie:** Which topics does MIT 6.0001 Lecture 1 cover, and what is an example of a static
semantic error in a programming language?

**Oczekiwane źródła:** `Lec1.pdf#p20` – static semantics (trafione na [1]), `Lec1.pdf#p2` – slajd
„TODAY / course info / what is computation / python basics…” (nie ma w top 5).

**Kontekst:** [2]–[4] to slajdy wykładu 1 o aspektach języków (`p22`, `p21`, `p18`).

**Odpowiedź:** jako tematy wykładu wymienia aspekty języków z [2]–[4] (a nie listę ze slajdu
„TODAY”), a przykład urywa się na „such as `3+”.

**Grupa:** B – pytanie złożone (+ parafraza „topics” vs „TODAY”, + D – ucięcie na `"`).

**Uzasadnienie:** strony licencyjne OCW z E1 zniknęły, ale ich miejsce zajęły sąsiednie slajdy
o pierwszej części pytania. Slajd „TODAY” nie zawiera słów „topics” ani „cover”. Przykład
`3+"hi"` urywa się przed cudzysłowem. Sędzia ocenił odpowiedź jako poprawną, choć tematy są inne
niż we wzorcu, a przykład jest ucięty – to przykład pobłażliwości sędziego.

### 9. `mit-6-0001/MIT6_0001F16_Lec10.pdf:easy-2`

recall@1/3/5 = 0 / 1 / 1, MRR 0,33; sędzia: poprawna (E1: poprawna)

**Pytanie:** What happens to lower-order terms when adding complexities?

**Oczekiwane źródło:** `Lec10.pdf#p21` – „Law of Addi!on for O(): used with sequen!al statements…
O(n) + O(n*n) = O(n+n2) = O(n2) because of dominant term” (trafione na [3]).

**Wyżej:** [1] `Lec11#p6` i [2] `Lec10#p24` – „COMPLEXITY CLASSES ORDERED LOW TO HIGH”.

**Grupa:** F – resztki zepsutych ligatur (+ parafraza).

**Uzasadnienie:** właśnie słowa kluczowe oczekiwanego slajdu zostały zepsute i naprawa ligatur ich
nie objęła („Addi!on”, „sequen!al” – `!` jest zamieniany tylko wtedy, gdy poprawione słowo jest
w słowniku korpusu). Pytanie mówi też „lower-order
terms”, a slajd – „dominant term”. [1] i [2] trafiają przez „complexities” i „lower”/„low”.
Odpowiedź jest w kontekście i jest poprawna.

### 10. `mit-6-0001/MIT6_0001F16_Lec10.pdf:easy-3`

recall@1/3/5 = 1 / 1 / 1, MRR 1; sędzia: **błędna** (E1: poprawna)

**Pytanie:** What complexity does finding out if a list is a subset of another list have?

**Oczekiwane źródło:** `Lec10.pdf#p33` – nagłówek „QUADRATIC COMPLEXITY” + opis i kod `isSubset`
(trafione na [1]).

**Kontekst:** [2] `Lec11#p10` (wyszukiwanie liniowe), [3] `Lec11#p12` (O(log n)), [4] `Lec11#p29`
(`genSubsets`, złożoność wykładnicza). Na [5], poza kontekstem, `Lec10#p34` – następny slajd z tym
samym kodem i analizą „O(len(L1)*len(L2))”.

**Odpowiedź:** „The provided context does not explicitly state the time complexity for determining
if one list is a subset of another.”

**Grupa:** E – odpowiedź w tytule slajdu (+ C: następny slajd na [5], + regresja przez reranking).

**Uzasadnienie:** odpowiedzią jest sam nagłówek slajdu [1], a model szuka jej w treści pod nim
i odmawia. W E1 slajd `p34` z jawną analizą był na [1] i odpowiedź była poprawna; po rerankingu
`p33` jest na [1], a `p34` spadł na [5]. Pomogłaby reguła w prompcie, że tytuł slajdu też jest
treścią, albo dołączenie następnego slajdu.

### 11. `mit-6-0001/MIT6_0001F16_Lec10.pdf:multi-1`

recall@1/3/5 = 0 / 0 / 0,5, MRR 0,25; sędzia: poprawna (E1: błędna)

**Pytanie:** Provide me the complexities that are lower than the complexity of finding an
intersection of two lists.

**Oczekiwane źródła:** `Lec10.pdf#p36` – `intersect`, O(len(L1)²) (trafione na [4]), `Lec10.pdf#p24`
– „COMPLEXITY CLASSES ORDERED LOW TO HIGH” (nie ma w top 5).

**Wyżej:** [1] `Lec10#p35` – poprzedni slajd z tym samym kodem `intersect`; [2] `Lec12#p27` –
scalanie list, złożoność liniowa; [3] `Lec11#p15` – wyszukiwanie binarne, O(log n).

**Odpowiedź:** wymienia O(log n) i liniową (z [2], [3]), pomija stałą i loglinear.

**Grupa:** B – pytanie dwuetapowe (+ duplikat na [1]).

**Uzasadnienie:** jak w E1 (przypadek 17): drugi krok (lista klas złożoności) zależy od wyniku
pierwszego (złożoność `intersect`), więc jedno zapytanie trafia tylko w pierwszy. Model wyciągnął
z kontekstu dwie klasy niższe od kwadratowej. Sędzia ocenił odpowiedź jako poprawną, choć jest
niepełna (2 z 4 klas).

### 12. `mit-6-0001/MIT6_0001F16_Lec11.pdf:easy-2`

recall@1/3/5 = 0 / 0 / 0, MRR 0; sędzia: poprawna (E1: poprawna)

**Pytanie:** Give me the complexity classes in order from lowest to highest.

**Oczekiwane źródło:** `Lec11.pdf#p5` – „COMPLEXITY CLASSES: RECAP” (nie ma w top 5; w E1 na [4]).

**Wyżej:** [1] `Lec11#p6` i [2] `Lec10#p24` – „COMPLEXITY CLASSES ORDERED LOW TO HIGH”; [3] `Lec11#p7`
i [4] `Lec10#p25` – tabela „COMPLEXITY GROWTH”.

**Grupa:** A – duplikat.

**Uzasadnienie:** ta sama lista klas jest na czterech slajdach w dwóch wykładach, a [1] pasuje do
pytania lepiej niż oczekiwany („ORDERED LOW TO HIGH”). Reranker wypchnął z top 5 kopię
z rozsypanym tekstem. recall = 0, a odpowiedź jest poprawna – metryka mierzy tu złoty zestaw,
nie retrieval.

### 13. `mit-6-0001/MIT6_0001F16_Lec2.pdf:easy-2`

recall@1/3/5 = 1 / 1 / 1, MRR 1; sędzia: **błędna** (E1: błędna)

**Pytanie:** Is it always possible to use while loop instead of for loop?

**Oczekiwane źródło:** `Lec2.pdf#p23` – „for VS while LOOPS / … can rewrite a for loop using
a while loop / … may not be able to rewrite a while loop using a for loop” (trafione na [1]).

**Odpowiedź:** „No, it is not always possible to rewrite a `while` loop using a `for` loop.”

**Grupa:** E – model odwrócił kierunek pytania.

**Uzasadnienie:** retrieval jest idealny, a slajd zawiera oba kierunki. Pytanie („use while
instead of for”) odpowiada punktowi „can rewrite a for loop using a while loop”, czyli „tak”.
Model dopasował je do drugiego punktu i odpowiedział o odwrotnej zamianie. Ten sam błąd był w E1.

### 14. `mit-6-0001/MIT6_0001F16_Lec2.pdf:easy-3`

recall@1/3/5 = 0 / 1 / 1, MRR 0,5; sędzia: poprawna (E1: poprawna)

**Pytanie:** What happens with the value in for loop every iteration?

**Oczekiwane źródło:** `Lec2.pdf#p19` – „CONTROL FLOW: for LOOPS / each time through the loop,
<variable> takes a value…” (trafione na [2]).

**Wyżej:** [1] `Lec3.pdf#p8` – „for LOOPS RECAP / for loops have a loop variable that iterates over
a set of values…”.

**Grupa:** A – duplikat (slajd RECAP z kolejnego wykładu).

**Uzasadnienie:** [1] powtarza informację z oczekiwanego slajdu (zmienna pętli przechodzi przez
kolejne wartości). Oba w kontekście, odpowiedź poprawna.

### 15. `mit-6-0001/MIT6_0001F16_Lec2.pdf:multi-1`

recall@1/3/5 = 0,5 / 0,5 / 1, MRR 1; sędzia: **błędna** (E1: błędna)

**Pytanie:** How does Python know which statements belong to a block of code, and what is the body
of the for loop that prints numbers from 0 to 4 in the lecture's example?

**Oczekiwane źródła:** `Lec2.pdf#p12` – „INDENTATION… how you denote blocks of code” (trafione na
[1]), `Lec2.pdf#p18` – „CONTROL FLOW: while and for LOOPS / … for n in range(5): print(n)”
(trafione na [5], poza kontekstem).

**Kontekst:** [2] `course-shell.md#Exercises` – ćwiczenie z `awk` i `print`; [3] `Lec1#p23` –
„PYTHON PROGRAMS”; [4] `Lec4#p27` – „HARDER SCOPE EXAMPLE”.

**Odpowiedź:** wcięcia poprawnie; „the specific example of a `for` loop printing numbers from 0
to 4 is not present in the materials”.

**Grupa:** B – pytanie złożone (+ `TOP_K`: brakujący slajd na [5]).

**Uzasadnienie:** w E1 slajdu `p18` nie było w top 5; teraz jest na [5], tuż za kontekstem. Miejsca
[2]–[4] zajmują fragmenty dopasowane przez pojedyncze słowa („print”, „statements”, „block”).
Druga część to też parafraza: pytanie opisuje kod słowami („prints numbers from 0 to 4”), slajd
ma sam kod (`range(5)`).

### 16. `mit-6-0001/MIT6_0001F16_Lec3.pdf:easy-2`

recall@1/3/5 = 0 / 1 / 1, MRR 0,5; sędzia: poprawna (E1: poprawna)

**Pytanie:** Is there a difference between using big and small letters in strings?

**Oczekiwane źródło:** `Lec3.pdf#p4` – „STRINGS / think of as a sequence of case sensitive
characters” (trafione na [2]).

**Wyżej:** [1] `Lec2.pdf#p4` – inny slajd „STRINGS / letters, special characters, spaces, digits…”.

**Grupa:** F – parafraza („big and small letters” vs „case sensitive”).

**Uzasadnienie:** [1] pasuje przez „strings” i „letters”, ale nie mówi o wielkości liter. Wyniki
obu są niskie i bliskie (−4,17 vs −4,63). Odpowiedź poprawna.

### 17. `mit-6-0001/MIT6_0001F16_Lec4.pdf:easy-1`

recall@1/3/5 = 1 / 1 / 1, MRR 1; sędzia: **błędna** (E1: poprawna)

**Pytanie:** What can we use to hide implementation details of a piece of code?

**Oczekiwane źródło:** `Lec4.pdf#p10` – „SUPRESS DETAILS with ABSTRACTION / … think of a piece of
code as a black box… / achieve abstraction with function specifications or docstrings” (trafione
na [1]).

**Odpowiedź:** „We can use function specifications or docstrings to hide the tedious coding details
of a piece of code [1].”

**Grupa:** E – odpowiedź w tytule slajdu (graniczny – surowość sędziego).

**Uzasadnienie:** oczekiwana odpowiedź („abstraction”) jest w nagłówku slajdu, a model wziął
ostatni punkt (czym osiąga się abstrakcję). Odpowiedź nie jest fałszywa, ale nie nazywa pojęcia,
o które chodzi we wzorcu. Ten sam wzór co w przypadku 10.

### 18. `mit-6-0001/MIT6_0001F16_Lec5.pdf:easy-1`

recall@1/3/5 = 0 / 1 / 1, MRR 0,5; sędzia: poprawna (E1: poprawna)

**Pytanie:** Does sorted(x) mutate x?

**Oczekiwane źródło:** `Lec5.pdf#p15` – „OTHER LIST OPERATIONS / sorted(L) returns sorted list, does
not mutate L” (trafione na [2]).

**Wyżej:** [1] `Lec5.pdf#p21` – „SORTING LISTS / calling sorted() does not mutate list…”.

**Grupa:** A – duplikat (ten sam co w przypadku 26 z E1).

**Uzasadnienie:** [1] to cały slajd o tej informacji i zasłużenie wygrywa. Oba w kontekście.

### 19. `mit-6-0001/MIT6_0001F16_Lec6.pdf:easy-2`

recall@1/3/5 = 0 / 1 / 1, MRR 0,5; sędzia: poprawna (E1: poprawna)

**Pytanie:** What does recursion do to the problem?

**Oczekiwane źródło:** `Lec6.pdf#p6` – „WHAT IS RECURSION? / … reduce a problem to simpler versions
of the same problem” (trafione na [2]).

**Wyżej:** [1] `Lec6.pdf#p5` – 97 znaków: „RECURSION / Recursion is the process of repeating items in
a self-similar way.”

**Grupa:** F – krótki slajd prawie bez treści (+ resztki ligatur).

**Uzasadnienie:** [1] to jednozdaniowa definicja ze słowem „recursion” w nagłówku i treści – krótki
chunk w całości o haśle pytania. Nie mówi, co rekurencja robi z problemem. W oczekiwanym slajdzie
zostały zepsute słowa („SemanScally”, „func0on”). Odpowiedź poprawna.

### 20. `mit-6-0001/MIT6_0001F16_Lec6.pdf:easy-4`

recall@1/3/5 = 0 / 1 / 1, MRR 0,5; sędzia: poprawna (E1: poprawna)

**Pytanie:** What is the formula for a sum of numbers from 0 to n?

**Oczekiwane źródło:** `Lec6.pdf#p16` – „EXAMPLE OF INDUCTION / 0 + 1 + 2 + 3 + … + n = (n(n+1))/2”
(trafione na [2]).

**Wyżej:** [1] `Lec5.pdf#p10` – „ITERATING OVER A LIST / compute the sum of elements of a list…
range(n) goes from 0 to n-1”.

**Grupa:** F – rozpraszacz leksykalny.

**Uzasadnienie:** [1] pasuje przez „sum”, „0” i „n”, ale to suma elementów listy, a nie wzór.
Oczekiwany slajd zawiera wzór dosłownie, a mimo to reranker ocenił go niżej (0,19 vs 0,73).
Odpowiedź poprawna.

### 21. `mit-6-0001/MIT6_0001F16_Lec6.pdf:multi-1`

recall@1/3/5 = 0,5 / 0,5 / 0,5, MRR 1; sędzia: poprawna (E1: błędna)

**Pytanie:** In the example of recursive multiplication that is used for explaining the relevance
of induction in coding the addition step guarantees correctness for size b. What plays that role
in recursive factorial?

**Oczekiwane źródła:** `Lec6.pdf#p17` – „RELEVANCE TO CODE?… by the addition step…” (trafione na
[1]), `Lec6.pdf#p10` – „FACTORIAL / … return n*factorial(n-1)” (nie ma w top 5).

**Wyżej (zamiast brakującego):** [2] `Lec11#p22` – „O() FOR RECURSIVE FACTORIAL / … return
n*fact_recur(n – 1)”.

**Grupa:** A – duplikat.

**Uzasadnienie:** w E1 ten duplikat był na [5], poza kontekstem; teraz jest na [2]. Informacja
z brakującego slajdu (krok rekurencyjny `n * fact(n-1)`) jest więc w kontekście z innego wykładu,
a odpowiedź jest poprawna.

### 22. `mit-6-0001/MIT6_0001F16_Lec7.pdf:easy-3`

recall@1/3/5 = 0 / 1 / 1, MRR 0,5; sędzia: poprawna (E1: poprawna)

**Pytanie:** How tests are designed when using glass box approach?

**Oczekiwane źródło:** `Lec7.pdf#p7` – „TESTING APPROACHES / … glass box testing – explore paths
through code” (trafione na [2]).

**Wyżej:** [1] `Lec7.pdf#p10` – „GLASS BOX TESTING / use code directly to guide design of test
cases…”.

**Grupa:** A – duplikat (ten sam co w przypadku 29 z E1).

**Uzasadnienie:** [1] to slajd poświęcony w całości glass box testing – lepsze źródło niż
oczekiwany przegląd podejść. Oba w kontekście.

### 23. `mit-6-0001/MIT6_0001F16_Lec7.pdf:multi-1`

recall@1/3/5 = 0,5 / 0,5 / 0,5, MRR 1; sędzia: **błędna** (E1: poprawna)

**Pytanie:** What should my function do when the user passes bad input, and why not just return an
error value?

**Oczekiwane źródła:** `Lec7.pdf#p23` – „WHAT TO DO WITH EXCEPTIONS? / … return an "error" value –
what value to choose? complicates code…” (trafione na [1]), `Lec7.pdf#p34` – „WHERE TO USE
ASSERTIONS? / … raise exceptions if users supplies bad data input” (nie ma w top 5).

**Kontekst:** [2] `Lec7.pdf#p24` – „don't return special values when an error occurred… instead,
raise an exception… raise ValueError("something is wrong")”.

**Odpowiedź:** „When a user passes bad input, your function should raise an exception (e.g.,
`raise ValueError(” – i nic więcej.

**Grupa:** D – ucięcie odpowiedzi na `"`.

**Uzasadnienie:** retrieval jest dużo lepszy niż w E1 (wtedy oba źródła były poza top 5): [1] i [2]
zawierają całą odpowiedź, więc brak `p34` nie szkodzi. Odpowiedź urywa się przy przepisywaniu
przykładu z [2], dokładnie przed `"something is wrong"`. W E1, bez tego przykładu w kontekście,
odpowiedź była pełna i poprawna.

### 24. `mit-6-0001/MIT6_0001F16_Lec8.pdf:easy-1`

recall@1/3/5 = 0 / 1 / 1, MRR 0,5; sędzia: poprawna (E1: błędna)

**Pytanie:** What are the two ways of using a class method with parameter "self"?

**Oczekiwane źródło:** `Lec8.pdf#p14` – „HOW TO USE A METHOD / conventional way: c.distance(zero) /
equivalent to: Coordinate.distance(c, zero)” (trafione na [2]).

**Wyżej:** [1] `Lec9.pdf#p4` – klasa vs instancja, „self is a parameter to methods in class
definition”.

**Grupa:** F – rozpraszacz (słowo „self”).

**Uzasadnienie:** w E1 slajdu `p14` nie było w top 5 (przypadek 31 z E1 – sąsiedzi); teraz jest
w kontekście i odpowiedź zmieniła się na poprawną. [1] wygrywa przez „self” i „methods”, ale nie
pokazuje sposobów wywołania.

### 25. `mit-6-0001/MIT6_0001F16_Lec8.pdf:easy-3`

recall@1/3/5 = 0 / 1 / 1, MRR 0,5; sędzia: poprawna (E1: poprawna)

**Pytanie:** What attributes did fractions class example have?

**Oczekiwane źródło:** `Lec8.pdf#p19` – „EXAMPLE: FRACTIONS / internal representation is two
integers – numerator, denominator” (trafione na [2]).

**Wyżej:** [1] `Lec9.pdf#p2` – „LAST TIME / abstract data types through classes / Coordinate
example / Fraction example…”.

**Grupa:** F – slajd z listą haseł (ten sam co w przypadku 32 z E1).

**Uzasadnienie:** [1] zawiera dosłownie „Fraction example”, ale żadnej informacji o atrybutach.
Odpowiedź poprawna.

### 26. `mit-6-0001/MIT6_0001F16_Lec8.pdf:multi-1`

recall@1/3/5 = 0,5 / 0,5 / 0,5, MRR 1; sędzia: **błędna** (E1: błędna)

**Pytanie:** What are the two parts of an object's data abstraction, and what are they for a Python
list?

**Oczekiwane źródła:** `Lec8.pdf#p4` – „WHAT ARE OBJECTS? / (1) an internal representation… (2) an
interface…” (trafione na [1]), `Lec8.pdf#p5` – „how are lists represented internally? linked list
of cells / how to manipulate lists? L[i], L[i:j], +…” (nie ma w top 5).

**Kontekst:** [2] `Lec8#p20` – „THE POWER OF OOP”; [3] `Lec8#p2` – „OBJECTS”; [4] `Lec7#p26` –
„EXAMPLE OF EXCEPTIONS” (lista studentów – „class list”).

**Odpowiedź:** dwie części poprawnie; dla listy – „it does not define the specific interface or
methods for a generic Python list”, do tego dopowiedzenie z [4] o liście studentów.

**Grupa:** C – odpowiedź na następnym slajdzie (ten sam przypadek co 33 z E1).

**Uzasadnienie:** `p5` to kontynuacja `p4` bez nagłówka – bez `p4` nie wiadomo, że mówi o abstrakcji
danych, więc samo wyszukiwanie go nie znajduje. [4] trafia przez słowo „list” w innym znaczeniu.
Pomoże dołączenie następnego slajdu do trafienia na [1] albo `read_source` w agencie.

### 27. `mit-6-0001/MIT6_0001F16_Lec9.pdf:easy-1`

recall@1/3/5 = 1 / 1 / 1, MRR 1; sędzia: **błędna** (E1: poprawna)

**Pytanie:** What happens if you try to create an attribute for a class instance outside of class
definition?

**Oczekiwane źródło:** `Lec9.pdf#p12` – „PYTHON NOT GREAT AT INFORMATION HIDING / … allows you to
create data attributes for an instance from outside class definition / a.size = "tiny" / it's not
good style to do any of these!” (trafione na [1]).

**Odpowiedź:** „Creating an attribute… outside the class definition is not considered good style
because… can lead to errors if the author of the class definition changes variable names later.”

**Grupa:** E – odpowiedź obok pytania.

**Uzasadnienie:** slajd [1] mówi wprost, że Python na to pozwala, a model odpowiedział na pytanie
„czy tak się robi” (zły styl, ryzyko z [2] `p11`), a nie „co się stanie”. Pomogłaby reguła
„najpierw odpowiedz wprost na pytanie”.

### 28. `mit-6-0001/MIT6_0001F16_Lec9.pdf:multi-1`

recall@1/3/5 = 0,5 / 0,5 / 0,5, MRR 1; sędzia: **błędna** (E1: poprawna)

**Pytanie:** Values of what kind of attributes change and of what kind do not change between two
instances of the same class?

**Oczekiwane źródła:** `Lec9.pdf#p4` – „class defines data and methods common across all instances…
data attribute values vary between instances” (trafione na [1] i [2]), `Lec9.pdf#p7` – „GROUPS OF
OBJECTS HAVE ATTRIBUTES (RECAP) / data attributes… / procedural attributes…” (nie ma w top 5).

**Kontekst:** [2] to drugi chunk `p4` (znaki 502–641, nakłada się z [1]); [3] `Lec9#p23` –
`__add__` dla `Rabbit`; [4] `Lec9#p21` – „class variables and their values are shared between all
instances of a class”.

**Odpowiedź:** „data attribute values change (vary), while class variable values do not change
(are shared)”.

**Grupa:** E – rozpraszacz w kontekście (graniczny; + nakładające się chunki, + regresja przez
reranking).

**Uzasadnienie:** [1] zawiera „class defines data and methods common across all instances”, więc
odpowiedź wzorcowa jest w kontekście, ale model wziął „class variables” z [4]. W E1 na [3] była
kopia `p7` z wykładu 8 (`Lec8#p9`, „methods (procedural attributes)”), a odpowiedź była poprawna;
teraz tej kopii nie ma w top 5, a slajd `p4` zajmuje dwa miejsca. Odpowiedź modelu jest prawdziwa
w Pythonie (zmienne klasy są wspólne), ale nie o to pyta wzorzec – do rozważenia przy złotym
zestawie.
