# Analiza błędów retrievalu w przebiegu bazowym (E1)

Przebieg: `20261115-190751_golden_docs_qwen3.5-4b.json` (embedding `qwen3-embedding:0.6b`, chunking
`recursive` 600/100, `TOP_K=4`, w wynikach zapisano top 5).

**Który przypadek uznajemy za błąd retrievalu:** pytanie z materiałów, w którym pierwszy chunk nie
pochodzi z oczekiwanego źródła (`mrr < 1`) albo któregoś oczekiwanego źródła nie ma w top 5
(`recall@5 < 1`). Takich pytań jest 36 (na 100 pytań z materiałów).

**Kategorie** (dla każdego chybionego źródła albo błędnego chunka na pierwszym miejscu):
- **duplikat** – wyżej jest inny fragment z tą samą informacją (np. powtórzony slajd),
- **exact** – pytanie wymaga dopasowania słów kluczowych (nazwy, symbole, kod), z którym embedding
  sobie nie radzi,
- **sąsiedzi** – informacja jest w fragmencie sąsiadującym z trafionym (np. pytanie na jednym
  slajdzie, odpowiedź na następnym),
- **parafraza** – fragment zawiera odpowiedź, ale innymi słowami niż pytanie,
- **inne** – pozostałe przyczyny (opisane przy przypadku).

Rozróżnienie duplikat / sąsiedzi: jeśli fragment wyżej **zawiera** potrzebną informację, to
duplikat (nawet gdy to sąsiedni slajd); jeśli tylko mówi o tym samym, a informacja jest w innym
fragmencie obok – sąsiedzi. Każdy przypadek ma jedną kategorię główną; czynniki poboczne są
w nawiasie.

Każdy przypadek: co było oczekiwane, co trafiło wyżej, kategoria i uzasadnienie. Pozycje [n] to
kolejność w retrievalu (model widzi [1]–[4]).

## Podsumowanie

| kategoria | liczba | przypadki |
|---|---|---|
| duplikat | 11 | 5, 7, 15, 16, 19, 20, 22, 23, 26, 29, 36 |
| parafraza | 7 | 2, 6, 12, 18, 24, 30, 32 |
| exact | 3 | 10, 21, 25 |
| sąsiedzi | 3 | 31, 33, 35 |
| inne – chunki bez treści (nagłówki, front matter, strona licencyjna OCW, slajdy tytułowe i „LAST TIME”) | 6 | 3, 8, 11, 13, 14, 34 |
| inne – pytanie złożone lub dwuetapowe | 3 | 4, 17, 28 |
| inne – rozmycie (odpowiedź to mała część chunka o czymś innym) | 2 | 9, 27 |
| inne – błąd etykiety w złotym zestawie | 1 | 1 |
| **razem** | **36** | |

**Duplikaty to w większości nie są prawdziwe błędy.** We wszystkich 11 przypadkach odpowiedź jest
w kontekście modelu (top 4) – z oczekiwanego źródła albo z jego kopii, a w 15, 19, 22, 26 i 29 chunk
na [1] jest równie dobrym albo lepszym źródłem niż oczekiwany. Metryki
retrievalu zaniżają tu wynik, bo złoty zestaw wskazuje jedną kopię informacji, która w wykładach MIT
występuje kilka razy (slajdy „RECAP” powtarzają poprzedni wykład, kolejne slajdy powtarzają kod).
Ocena odpowiedzi przez sędziego tych przypadków nie karze.

**Pytania bez żadnego oczekiwanego źródła w top 5** (recall@5 = 0): 13 (strona OCW), 20
(odpowiedź i tak jest w duplikacie na [4]), 25 (exact – „projector”), 30 (parafraza), 31 (sąsiedzi).

### Czynniki, które powtarzają się w wielu przypadkach

Liczby dotyczą wszystkich 100 pytań z materiałów (top 4, czyli tego, co widzi model):

- **Chunki bez treści** – 22 pytania mają w kontekście co najmniej jeden taki chunk: sam nagłówek
  Markdown (13 chunków, np. „## The shell language (bash)” – 28 znaków), sam front matter YAML
  (8), strona licencyjna OCW (7 – jest w każdym z 12 PDF-ów, identyczna) i slajd tytułowy
  „(download slides and .py files…)” (7). Krótki chunk złożony z hasła tematu ma embedding bliski
  każdemu pytaniu na ten temat. Są przyczyną główną w 6 przypadkach i poboczną w kolejnych 6
  (4, 7, 9, 25, 30, 32).
- **Zepsute ligatury w PDF-ach** – „ti” i „ft” w wykładach 6, 10, 11 i 12 (ok. 84 z 396 stron)
  zamieniają się w „A”, „;”, „S”, „Y” albo „_” („soluAon”, „;me”, „addiSon”, „le_”). Psują dokładnie
  słowa kluczowe (exponential, iterations, abstraction, induction) – przypadki 16, 18, 21, 23, 28.
- **Rozsypany tekst slajdów** – podpisy diagramów wmieszane w treść, kolumny rozdzielone (17, 20,
  23, 34).
- **Nakładające się chunki** jednego bloku zajmują dwa miejsca w kontekście (12, 36).
- **Komentarze Liquid** (`{% comment %}` z notatkami dla prowadzących) są indeksowane jak treść
  (6; 8 bloków Markdown je zawiera).
- **Pytania złożone** – 15 z 36 przypadków to pytania `multi`. W pytaniach typu „ćwiczenie +
  pojęcie” (11, 12) ćwiczenie jest tylko wstępem pytania, a mimo to jest w `source_ids`.

### Co z tego wynika dla E2

Kolejność według liczby przypadków, które zmiana może naprawić:

1. **Usunięcie chunków bez treści** (inne – 6 + poboczne 6): doklejać nagłówek do następnego chunka
   zamiast osobnego chunka, pomijać front matter (albo zostawić tylko `title`/`description` jako
   kontekst), pomijać stronę licencyjną OCW i slajdy tytułowe, deduplikować identyczne teksty.
2. **Nagłówek sekcji / tytuł slajdu w każdym chunku** (contextual chunk headers): pomaga przy
   rozmyciu (9, 27), sąsiadach bez nagłówka (33) i parafrazie, gdy nagłówek mówi więcej niż
   treść (5, 32).
3. **Wyszukiwanie hybrydowe BM25 + dense** (w Qdrancie jest już miejsce na wektor `bm25`): exact
   (10, 21, 25), częściowo rozmycie (27).
4. **Reranking** (cross-encoder oceniający pytanie razem z chunkiem, na szerszej puli kandydatów,
   np. top 20–50): poprawia kolejność, gdy właściwy chunk jest wśród kandydatów i sam zawiera
   odpowiedź. Pasuje do sąsiadów 35 (oczekiwany slajd na [2], różnica 0,005) i 31 (p14 sam
   odpowiada – „conventional way… equivalent to…” – jeśli jest w puli), a także do przypadków, gdzie
   oczekiwany chunk przegrał niewielką różnicą: parafraza (2, 32), exact (21), rozmycie (27). Koszt:
   dodatkowy model (np. `Qwen3-Reranker-0.6B`; do sprawdzenia, jak uruchomić go lokalnie, bo Ollama
   nie ma osobnego endpointu do rerankingu) i N wywołań na pytanie.
5. **Dołączanie sąsiednich chunków / slajdów** do trafień (p±1): tam, gdzie informacja jest
   rozdzielona albo fragment bez poprzedniego jest niezrozumiały – sąsiedzi 33 (p5 bez nagłówka,
   kontynuacja p4; reranker oceniałby go bez tego kontekstu), a także 6 i 30. Da się połączyć
   z rerankingiem: najpierw reranking szerszej puli, potem dołączenie sąsiadów najlepszych trafień.
6. **Różnorodność kontekstu** (MMR albo usuwanie prawie-duplikatów): zwalnia miejsca zajęte przez
   duplikaty i nakładające się chunki (12, 17, 36). Nie poprawi recall wobec obecnego złotego
   zestawu, ale da miejsce na inne źródła.
7. **Naprawa ligatur w parsowaniu PDF** (16, 18, 21, 23, 28) – to zmiana parsowania/normalizacji,
   która według AGENTS.md wymaga Waszej zgody (psuje odtwarzanie tekstu starszych wyników).
8. **Parafraza** (7) – przepisanie zapytania (query rewriting / HyDE) albo reranker (pkt 4); pytania
   złożone i dwuetapowe (4, 17, 28) – dekompozycja zapytania, naturalnie w agencie (E3).
9. **Złoty zestaw** (do decyzji, niczego nie zmieniałem): w przypadku 1 `source_ids` wskazuje
   `#Use cases` zamiast wstępu wykładu z definicją; przy duplikatach (np. 19, 20, 36) można
   rozważyć dopuszczenie kilku równoważnych źródeł.

Klasyfikacja jest ręczna i w kilku przypadkach graniczna (2, 18, 27, 32 – mogłyby być w innej
kategorii); uzasadnienie przy każdym przypadku pokazuje, dlaczego wybrałem tę, a nie inną.

## Przypadki

### 1. `missing-semester/agentic-coding.md:multi-1`

recall@1/3/5 = 0 / 0 / 1, MRR 0,25

**Pytanie:** What are coding agents, and which of their capabilities does the lecture suggest
practicing on an unfamiliar codebase?

**Oczekiwane źródła:** `#Use cases` (trafione na [5]), `#Exercises` (trafione na [4]).

**Wyżej:** [1] `development-environment.md#Coding agents` – 108 znaków: „Coding agents are covered
in depth in the Agentic Coding lecture”; [2] wstęp wykładu `agentic-coding.md` (bez sekcji) –
zawiera definicję „Coding agents are conversational AI models with access to tools…”; [3]
`#Advanced agents` (AGENTS.md).

**Kategoria:** inne – błąd etykiety w złotym zestawie (+ krótki chunk-odsyłacz).

**Uzasadnienie:** definicja z odpowiedzi wzorcowej („conversational AI models with access to
tools… live either in the IDE or in standalone command-line or GUI tools”) jest dosłownie we wstępie
wykładu (`agentic-coding.md`, bez sekcji), który retrieval znalazł na [2]. Sekcja `#Use cases`
definicji nie zawiera – to lista zastosowań. Retrieval zadziałał więc dobrze (definicja na [2],
ćwiczenie na [4]), a źle jest ustawione `source_ids`: zamiast `#Use cases` powinien być wstęp
wykładu. Osobno: [1] to 108-znakowy odsyłacz do innego wykładu – mówi tylko, że temat jest gdzie
indziej, ale ma najwyższy wynik, bo w całości dotyczy hasła „coding agents”. Do rozważenia
poprawka `source_ids` (decyzja należy do Was – nie zmieniałem złotego zestawu).

### 2. `missing-semester/code-quality.md:easy-3`

recall@1/3/5 = 0 / 1 / 1, MRR 0,5

**Pytanie:** What approach to learning regular expressions does the lecture recommend?

**Oczekiwane źródło:** `#Learning regex` (trafione na [2], różnica wyniku 0,044).

**Wyżej:** [1] `#Regular expressions` – „To help build intuition, below are some examples… use an
online regex tester like regex101 to develop and debug regular expressions”.

**Kategoria:** parafraza.

**Uzasadnienie:** fragment oczekiwany mówi „regex” i „We recommend learning the fundamentals…
then looking at regex references as you need them”, pytanie – „regular expressions” i „approach
to learning”. Fragment na [1] zawiera pełną nazwę „regular expressions” i słownictwo bliskie
nauce („build intuition”, „develop and debug”), ale nie mówi, jak się uczyć. To nie duplikat
(inna informacja) ani sąsiad (odpowiedzi nie ma w okolicy [1], tylko w osobnej sekcji). Odpowiedź
jest w kontekście modelu, więc błąd jest łagodny.

### 3. `missing-semester/command-line-environment.md:multi-1`

recall@1/3/5 = 0 / 0 / 0,5, MRR 0,25

**Pytanie:** How does shell scripting differ from most programming languages, and how do the
lecture's exercises suggest making your shell environment customized and reproducible across
machines?

**Oczekiwane źródła:** wstęp wykładu `command-line-environment.md` (trafiony na [4]),
`#Aliases and Dotfiles` (nie ma w top 5).

**Wyżej:** [1] `course-shell.md#The shell language (bash)` – 28 znaków, sam nagłówek; [2]
`course-shell.md#Topic 1: The Shell` – 66 znaków, nagłówek + komentarz; [3] front matter
`course-shell.md` (YAML: tytuł, data, id wideo).

**Kategoria:** inne – chunki złożone z samego nagłówka / front matter (pierwsza część pytania);
parafraza (druga część – `#Aliases and Dotfiles`).

**Uzasadnienie:** trzy pierwsze chunki nie zawierają żadnej treści – to nagłówki i metadane,
które w całości składają się ze słowa „shell”, więc ich embedding jest bliski każdemu pytaniu
o shell. Nie pasują do żadnej z 4 kategorii (nie mają informacji, którą można by zduplikować).
Sekcja ćwiczeń mówi „Create a folder for your dotfiles and set up version control… install your
dotfiles quickly… on a new machine”, a pytanie – „customized and reproducible across machines”;
słowa „dotfiles”, „alias”, „ln -s” w pytaniu nie padają – to parafraza. Dodatkowo pytanie ma dwie
części, a jeden wektor pytania jest „średnią” obu tematów.

### 4. `missing-semester/command-line-environment.md:multi-2`

recall@1/3/5 = 0 / 0,5 / 0,5, MRR 0,33

**Pytanie:** How does a command-line program report errors, both in its output streams and in its
exit status, and how can the shell react to them?

**Oczekiwane źródła:** `#Return codes` (trafione na [3]), `#Streams` (nie ma w top 5).

**Wyżej:** [1] `course-shell.md#The shell language (bash)` – sam nagłówek (28 znaków); [2]
`#The Command Line Interface` – przykładowy skrypt z `exit 1` / `exit 0` i `grep 'error'`.
Dalej [4] front matter wykładu, [5] spis pojęć „Arguments, Streams, Environment variables, Return
codes, Signals”.

**Kategoria:** inne – chunk z samym nagłówkiem na [1] i pytanie złożone (`#Streams`).

**Uzasadnienie:** [1] znów to pusty nagłówek. [2] trafia przez słowa z kodu (`exit`, `error`),
ale nie wyjaśnia mechanizmu. Brakujący fragment o stderr („The standard error is an alternative
stream that is intended for programs to report warnings and other types of issues”) jest
sformułowany blisko pytania, więc to nie parafraza. To ok. 1/5 długiej sekcji `#Streams` (pipe,
`fzf`, przekierowania), a pytanie ma trzy części (streams, exit status, reakcja shella) – jego
wektor wypada bliżej ogólnych fragmentów o programach CLI ([2], [5]) niż konkretnego akapitu
o stderr. Zaliczam do „inne” (pytanie złożone), a nie do „sąsiadów”, bo [5] nie sąsiaduje
z akapitem o stderr.

### 5. `missing-semester/course-shell.md:easy-1`

recall@1/3/5 = 0 / 1 / 1, MRR 0,33

**Pytanie:** How is the Missing Semester class structured?

**Oczekiwane źródło:** `#Class structure` (trafione na [3] i [5]).

**Wyżej:** [1] `#Who are we?` (2. chunk) – „We make all the course materials and recordings of the
lectures freely available online”; [2] `#Exercises` – „We have not written solutions for the
exercises… post in #missing-semester-forum”.

**Kategoria:** duplikat (częściowy).

**Uzasadnienie:** odpowiedź wzorcowa składa się z kilku faktów: liczba i długość wykładów,
niezależność wykładów, nagrania online, ćwiczenia. Fragmenty [1] i [2] powtarzają część z nich
(nagrania wykładów dostępne online, ćwiczenia i forum na Discordzie) innymi słowami w innych
sekcjach, a pytanie jest ogólne („how is the class structured”), więc każdy fragment o organizacji
zajęć jest mu bliski. Nagłówek „Class structure” pasuje do pytania dosłownie, ale to za mało przy
ok. 500 znakach treści chunka.

### 6. `missing-semester/course-shell.md:easy-2`

recall@1/3/5 = 0 / 0 / 1, MRR 0,2

**Pytanie:** What problem is the Missing Semester class trying to address?

**Oczekiwane źródło:** `#Motivation` – trafiony tylko 2. chunk sekcji na [5]; 1. chunk (opis
problemu) nie ma w top 5.

**Wyżej:** [1] `#Exercises` – „We have not written solutions for the exercises… #missing-semester-forum”;
[2] `#Who are we?` – „We are not paid to teach this class…”; [3], [4] `agentic-coding.md#Use cases`
– komentarze prowadzącego `{% comment %}` z frazą „Some prompts to try in the missing-semester
repo”, „Show usage in Missing Semester”.

**Kategoria:** parafraza (+ sąsiedzi wewnątrz sekcji, + szum z komentarzy Liquid).

**Uzasadnienie:** opis problemu („we forget that this applies just as much to our use of the
computer… many of us utilize only a small fraction of those tools… blindly copy-paste commands”)
nie używa słów „problem” ani „address” – to opis sytuacji, który pytanie nazywa problemem.
Trafiony 2. chunk zaczyna się od „This class is an attempt to address this” – „this” odnosi się do
poprzedniego chunka, czyli opis problemu jest u sąsiada (podział sekcji w środku myśli). Wyżej są
fragmenty o samych zajęciach, a [3]–[4] trafiają tylko przez nazwę „Missing Semester” w komentarzach
dla prowadzących, które nie są treścią wykładu (`{% comment %}…{% endcomment %}` jest indeksowany).
Główna przyczyna to parafraza, bo nawet 2. chunk ma niski wynik (0,598).

### 7. `missing-semester/course-shell.md:easy-3`

recall@1/3/5 = 0 / 1 / 1, MRR 0,33

**Pytanie:** Why does `cd` have to be built into the shell rather than be a standalone program?

**Oczekiwane źródło:** `#Exercises` – ćwiczenie z tym pytaniem i podpowiedzią „think about what a
child process can and cannot affect in its parent” (trafione na [3]).

**Wyżej:** [1] `#Navigating in the shell` – „`cd`… This command is actually built into the shell, and
isn't a separate program (i.e., `which cd` will say "no cd found")”; [2] sam nagłówek
`#The shell language (bash)` (28 znaków).

**Kategoria:** duplikat.

**Uzasadnienie:** ta sama informacja – „cd jest wbudowane w shell, a nie jest osobnym programem” –
występuje dwa razy: w treści wykładu ([1]) i w ćwiczeniu (oczekiwane). Fragment [1] pasuje do
pytania niemal słowo w słowo, ale nie mówi *dlaczego* (procesy potomne); powód jest tylko
w podpowiedzi ćwiczenia. Oczekiwany chunk jest w kontekście, więc model ma, czego potrzebuje.
Na [2] znów pusty nagłówek.

### 8. `missing-semester/course-shell.md:easy-4`

recall@1/3/5 = 0 / 0 / 1, MRR 0,25

**Pytanie:** What will the lecture following the shell introduction cover?

**Oczekiwane źródło:** `#Next steps` (trafione na [4]).

**Wyżej:** [1] front matter `course-shell.md` (YAML z tytułem „Course Overview + Introduction to the
Shell”); [2] `#Topic 1: The Shell` – nagłówek + komentarz „lecturer: Jon”; [3] sam nagłówek
`#The shell language (bash)`. Na [5] slajd tytułowy MIT „WELCOME! 6.0001 LECTURE 1”.

**Kategoria:** inne – chunki bez treści (front matter, nagłówki).

**Uzasadnienie:** trzy pierwsze chunki to metadane i nagłówki: pasują do słów „lecture”, „shell”,
„introduction” (tytuł wykładu dosłownie zawiera „Introduction to the Shell”), ale nie mają żadnej
informacji. Oczekiwany fragment („In the next lecture, we will talk about how to perform and
automate more complex tasks”) jest dopiero na [4] – częściowo przez parafrazę („lecture following”
vs „next lecture”), ale główny problem to puste chunki, które wypychają treść w dół.

### 9. `missing-semester/debugging-profiling.md:multi-1`

recall@1/3/5 = 0,5 / 0,5 / 0,5, MRR 1

**Pytanie:** How should you format debug print/log output so it is useful later, and what does the
merge sort exercise suggest using instead of prints to find the bug?

**Oczekiwane źródła:** `#Debugging (2)` – ćwiczenie z merge sortem (trafione na [1] i [5]),
`#Visualizing Performance Data` (nie ma w top 5).

**Wyżej (zamiast brakującego):** [3] i [4] `#Printf Debugging and Logging` – „A first approach to
debug a program is to add print statements…”, „it's often worthwhile to convert those prints into
proper log statements… you'll already have the diagnostic information you need”; [2] sam nagłówek
`# Debugging` (11 znaków).

**Kategoria:** inne – rozmycie: odpowiedź to jeden akapit w chunku o innym temacie (+ pytanie
złożone).

**Uzasadnienie:** brakujący akapit jest sformułowany prawie jak pytanie („When adding print or log
statements for debugging, consider formatting the output so it can be easily graphed later”), więc
to nie parafraza. Leży jednak w sekcji o wizualizacji wydajności, a jego chunk zaczyna się od
„## Visualizing Performance Data / Humans spot patterns in graphs…” – wektor chunka opisuje
wykresy, a nie logowanie. Sekcja `#Printf Debugging and Logging` jest tematycznie bliższa pytaniu
(print, log, „useful later”), ale mówi o czymś innym (zamiana printów na logi), więc to nie duplikat.
Druga część pytania (merge sort) zajmuje dwa miejsca w kontekście.

### 10. `missing-semester/development-environment.md:multi-1`

recall@1/3/5 = 0,5 / 0,5 / 0,5, MRR 1

**Pytanie:** What is a key limitation of AI autocomplete, and how does the fizz buzz example use Vim
to fix code that is not at the cursor, e.g., the missing call to `main`?

**Oczekiwane źródła:** `#Autocomplete` (trafione na [1], ale 1. chunk sekcji – zdanie o ograniczeniu
„it can only provide completions at the cursor” jest w dalszej części), `#Putting it all together`
(nie ma w top 5).

**Wyżej (zamiast brakującego):** [2] `#Inline chat` („differs from autocomplete, which only
completes code beyond the cursor”), [3] ćwiczenie z agentami, [4] ćwiczenie z linterem i agentem
AI, [5] `agentic-coding.md#Use cases`.

**Kategoria:** exact (+ pytanie złożone).

**Uzasadnienie:** brakujący fragment to kod `fizz_buzz` i lista klawiszy Vima (`G`, `o`,
`if __name__ == "__main__": main()`, `<ESC>`). Łączą go z pytaniem tylko słowa kluczowe – „fizz
buzz”, „Vim”, `main` – a reszta pytania (AI, autocomplete, cursor) ciągnie wektor w stronę
fragmentów o narzędziach AI. Wyszukiwanie leksykalne (BM25) znalazłoby „fizz buzz” bez trudu;
embedding listy komend i kodu słabo przypomina pytanie w języku naturalnym. [2] częściowo
powtarza informację o ograniczeniu autocomplete („only completes code beyond the cursor”), więc
pierwsza część pytania jest w kontekście nawet bez dalszego chunka `#Autocomplete`.

### 11. `missing-semester/shipping-code.md:multi-1`

recall@1/3/5 = 0,5 / 0,5 / 0,5, MRR 1

**Pytanie:** One exercise asks you to create and inspect a lockfile. What is a lock file, and why are
exact pins appropriate for applications but not for libraries?

**Oczekiwane źródła:** `#Reproducibility` (trafione na [1] i [2]), `#Exercises` (nie ma w top 5).

**Wyżej (zamiast brakującego):** [3] `command-line-environment.md` – `tldr`; [4]
`debugging-profiling.md#Exercises` i [5] `command-line-environment.md#Exercises` – oba to sam
nagłówek „# Exercises” (11 znaków).

**Kategoria:** inne – puste chunki-nagłówki (+ źródło tylko z treści pytania, nie z odpowiedzi).

**Uzasadnienie:** odpowiedź w całości jest w `#Reproducibility` ([1] i [2]: lock file, pinning,
biblioteki vs aplikacje). Ćwiczenie („Create a lockfile and inspect it”) jest tylko wstępem
pytania – nie zawiera niczego, czego wymaga odpowiedź. Słowo „exercise” ściągnęło jednak dwa
11-znakowe chunki z samym nagłówkiem „# Exercises” z innych wykładów, które wyprzedziły właściwe
ćwiczenie. Dla oceny generacji brak tego źródła nie szkodzi; dla metryki recall to strata 0,5.

### 12. `missing-semester/version-control.md:multi-1`

recall@1/3/5 = 0,5 / 0,5 / 0,5, MRR 1

**Pytanie:** In the merge conflict exercise you create branches `salty` and `sweet`. What is a branch
name like `master` in Git's data model, and how does it differ from a commit object?

**Oczekiwane źródła:** `#Exercises` (trafione na [1], [3], [4]), `#References` (nie ma w top 5).

**Wyżej (zamiast brakującego):** trzy chunki ćwiczeń; [1] i [4] nakładają się (oba zawierają
„Commit it, then create two branches: `git branch salty` and `git branch sweet`” – overlap 100
znaków); [2] `#Branching and merging` – lista komend `git branch`, `git merge`; [5] rysunek historii
z gałęziami.

**Kategoria:** parafraza (+ duplikat przez overlap chunków).

**Uzasadnienie:** odpowiedź („Git's solution… human-readable names for SHA-1 hashes, called
"references". References are pointers to commits. Unlike objects, which are immutable, references
are mutable”) nie używa słów z pytania: pytanie mówi „branch name”, tekst – „reference”. Słowo
`master` jest w obu, ale to za mało. Jednocześnie wstęp pytania ze słowami `salty`, `sweet`
(dokładne dopasowanie) zajmuje trzy pozycje kontekstu tym samym ćwiczeniem, z czego dwie to
nakładające się chunki z tym samym zdaniem. Ćwiczenie, jak w przypadku 11, jest tylko wstępem pytania.

### 13. `mit-6-0001/MIT6_0001F16_Lec1.pdf:easy-1`

recall@1/3/5 = 0 / 0 / 0, MRR 0

**Pytanie:** What is the collaboration policy for problem sets in MIT 6.0001?

**Oczekiwane źródło:** `Lec1.pdf#p4` – slajd „COURSE POLICIES / Collaboration / may collaborate with
anyone…” (nie ma w top 5).

**Wyżej:** wszystkie pięć pozycji to ta sama ostatnia strona PDF-ów (`Lec3#p21`, `Lec4#p35`,
`Lec8#p21`, `Lec1#p35`, `Lec5#p24`): „MIT OpenCourseWare / https://ocw.mit.edu / 6.0001
Introduction to Computer Science and Programming in Python / Fall 2016 / For information about
citing these materials or our Terms of Use…” – identyczny tekst, identyczny wynik 0,627.

**Kategoria:** inne – boilerplate (strona licencyjna OCW powtórzona w każdym PDF).

**Uzasadnienie:** to dosłowne duplikaty, ale bez żadnej informacji, o którą pyta pytanie, więc nie
pasują do kategorii „duplikat” (ta sama informacja w innym miejscu). Trafiają, bo zawierają nazwę
kursu „6.0001” i słowa „MIT”, „course”, „terms of use” (zbliżone do „policy”). Ponieważ ta strona
jest w każdym z 12 PDF-ów, jedno pytanie z nazwą kursu wypełnia nią cały top 5. Oczekiwany slajd
mówi „psets” zamiast „problem sets” i ma formę hasłową – to dodatkowo osłabia dopasowanie, ale bez
boilerplate'u prawdopodobnie byłby w top 5.

### 14. `mit-6-0001/MIT6_0001F16_Lec1.pdf:multi-1`

recall@1/3/5 = 0,5 / 0,5 / 0,5, MRR 1

**Pytanie:** Which topics does MIT 6.0001 Lecture 1 cover, and what is an example of a static
semantic error in a programming language?

**Oczekiwane źródła:** `Lec1.pdf#p20` – static semantics (trafione na [1]), `Lec1.pdf#p2` – slajd
„TODAY / course info / what is computation / python basics…” (nie ma w top 5).

**Wyżej (zamiast brakującego):** [2]–[5] to strona licencyjna OCW z czterech wykładów (wynik 0,615).

**Kategoria:** inne – boilerplate (+ parafraza).

**Uzasadnienie:** jak w przypadku 13 – nazwa kursu „MIT 6.0001” w pytaniu ściąga cztery kopie
strony licencyjnej, które zajmują całą resztę top 5. Brakujący slajd nazywa się „TODAY” i nie
zawiera słów „topics” ani „cover” – pytanie o tematy wykładu i nagłówek „TODAY” to parafraza, więc
slajd i tak miałby słabe dopasowanie, ale bez boilerplate'u miałby wolne miejsce w top 5.

### 15. `mit-6-0001/MIT6_0001F16_Lec10.pdf:easy-3`

recall@1/3/5 = 0 / 1 / 1, MRR 0,5

**Pytanie:** What complexity does finding out if a list is a subset of another list have?

**Oczekiwane źródło:** `Lec10.pdf#p33` – „QUADRATIC COMPLEXITY / determine if one list is subset of
second…” + kod `isSubset` (trafione na [2]).

**Wyżej:** [1] `Lec10.pdf#p34` – następny slajd: ten sam nagłówek „QUADRATIC COMPLEXITY”, ten sam kod
`isSubset` i analiza „O(len(L1)*len(L2))… O(len(L1)²)”.

**Kategoria:** duplikat.

**Uzasadnienie:** slajd [1] powtarza nagłówek i kod z oczekiwanego slajdu i dodatkowo zawiera
odpowiedź (złożoność kwadratowa z uzasadnieniem). To typowy dla wykładów MIT ciąg slajdów, w którym
kolejny powtarza poprzedni i coś dodaje. Retrieval nie popełnił tu błędu merytorycznego – [1] jest
nawet lepszym źródłem niż oczekiwane. Dalej [3] (`genSubsets`, złożoność wykładnicza) trafia przez
słowo „subset”.

### 16. `mit-6-0001/MIT6_0001F16_Lec10.pdf:easy-4`

recall@1/3/5 = 0 / 1 / 1, MRR 0,5

**Pytanie:** What are the problems when trying to understand the efficiency of a program?

**Oczekiwane źródło:** `Lec10.pdf#p4` – „WANT TO UNDERSTAND EFFICIENCY OF PROGRAMS / Challenges in
understanding efficiency… a program can be implemented in many different ways…” (trafione na [2]).

**Wyżej:** [1] `Lec11.pdf#p3` – „WHY WE WANT TO UNDERSTAND EFFICIENCY OF PROGRAMS / how can we reason
about an algorithm… how can we relate choices in algorithm design to the time efficiency…”.

**Kategoria:** duplikat (częściowy – powtórzony slajd z kolejnego wykładu).

**Uzasadnienie:** wykład 11 zaczyna się od niemal tego samego slajdu co wykład 10 (prawie ten sam
nagłówek), ale z inną treścią: zamiast trudności wymienia pytania, na które chcemy odpowiedzieć.
Informacja jest podobna, lecz nie ta sama, więc to duplikat tematu, nie odpowiedzi. Dodatkowo
pytanie mówi „problems”, a slajd – „Challenges” (lekka parafraza), a tekst obu slajdów jest
uszkodzony przez parsowanie PDF: ligatura „ti” zamieniła się w „A” albo „;” („soluAon”,
„computaAonal”, „implementaAon”, „;me”, „par;cular”), co psuje embedding słów kluczowych.

### 17. `mit-6-0001/MIT6_0001F16_Lec10.pdf:multi-1`

recall@1/3/5 = 0,5 / 0,5 / 0,5, MRR 1

**Pytanie:** Provide me the complexities that are lower than the complexity of finding an intersection
of two lists.

**Oczekiwane źródła:** `Lec10.pdf#p36` – `intersect`, O(len(L1)²) (trafione na [1]), `Lec10.pdf#p24` –
„COMPLEXITY CLASSES ORDERED LOW TO HIGH” (nie ma w top 5).

**Wyżej (zamiast brakującego):** [2] `Lec10.pdf#p35` – poprzedni slajd z tym samym kodem `intersect`;
[3] `Lec12#p27` – złożoność scalania list; [4] `Lec11#p20` – „LINEAR COMPLEXITY”; [5] `Lec12#p25` –
przykład scalania.

**Kategoria:** inne – pytanie dwuetapowe (+ duplikat na [2]).

**Uzasadnienie:** żeby odpowiedzieć, trzeba najpierw ustalić złożoność `intersect` (kwadratowa),
a potem znaleźć listę klas złożoności. Pytanie opisuje szczegółowo pierwszy krok („intersection
of two lists”), a drugi tylko ogólnie („complexities that are lower”), więc wektor pytania trafia
w slajdy o `intersect` i o operacjach na dwóch listach (scalanie). Slajd p35 to duplikat p36 (ten
sam kod) i zajmuje miejsce. Brakujący slajd p24 ma dodatkowo rozsypany tekst (notacja O oddzielona
od nazw klas) – ale jego czysta kopia jest w wykładzie 11 (`Lec11#p6`, zob. przypadek 19), której też
nie ma w top 5. Jeden wektor nie obsłuży pytania, którego drugi krok zależy od wyniku pierwszego
– to przypadek dla agenta (E3), który może wyszukać dwa razy.

### 18. `mit-6-0001/MIT6_0001F16_Lec11.pdf:easy-1`

recall@1/3/5 = 0 / 1 / 1, MRR 0,5

**Pytanie:** What game was given as example of exponential complexity?

**Oczekiwane źródło:** `Lec11.pdf#p25` – „EXPONENTIAL COMPLEXITY / recursive functions where more than
one recursive call… Towers of Hanoi” (trafione na [2]).

**Wyżej:** [1] `Lec11.pdf#p32` – inny slajd z nagłówkiem „EXPONENTIAL COMPLEXITY” (wyprowadzenie
złożoności zbioru potęgowego, wzory `tn = tn-1 + …`).

**Kategoria:** parafraza.

**Uzasadnienie:** slajd [1] ma ten sam nagłówek, ale inną treść (nie ma w nim gry), więc to nie
duplikat informacji. Oczekiwany slajd odpowiada nazwą własną „Towers of Hanoi”, ale nigdzie nie mówi,
że to gra – związek „game” ↔ „Towers of Hanoi” jest tylko w wiedzy czytelnika, nie w tekście. Pytanie
pasuje więc do obu slajdów głównie przez „exponential complexity”, a [1] ma więcej słów
o złożoności. W obu tekstach parsowanie zepsuło ligaturę „ti” („exponen;al”, „func;ons”), więc
nawet słowo „exponential” w treści slajdu nie pasuje dosłownie. Odpowiedź jest w kontekście.

### 19. `mit-6-0001/MIT6_0001F16_Lec11.pdf:easy-2`

recall@1/3/5 = 0 / 0 / 1, MRR 0,25

**Pytanie:** Give me the complexity classes in order from lowest to highest.

**Oczekiwane źródło:** `Lec11.pdf#p5` – „COMPLEXITY CLASSES: RECAP” (trafione na [4]).

**Wyżej:** [1] `Lec11.pdf#p6` – „COMPLEXITY CLASSES ORDERED LOW TO HIGH / O(1): constant / O(log n):
logarithmic / …”; [2] `Lec10.pdf#p24` – ten sam slajd z wykładu 10 (tekst rozsypany); [3]
`Lec10.pdf#p23` – „COMPLEXITY CLASSES / O(1) denotes constant running time…” (oryginał slajdu RECAP).

**Kategoria:** duplikat.

**Uzasadnienie:** ta sama lista klas złożoności występuje na czterech slajdach w dwóch wykładach
(wykład 11 powtarza slajdy z wykładu 10 jako „recap”). [1] odpowiada na pytanie nawet lepiej niż
oczekiwany slajd, bo ma w nagłówku „ORDERED LOW TO HIGH” – dosłownie to, o co pyta pytanie.
Retrieval zadziałał dobrze; złoty zestaw wskazuje tylko jedną z czterech równoważnych kopii.

### 20. `mit-6-0001/MIT6_0001F16_Lec11.pdf:easy-3`

recall@1/3/5 = 0 / 0 / 0, MRR 0

**Pytanie:** What is the third step of bisection algorithm?

**Oczekiwane źródło:** `Lec11.pdf#p11` – „BISECTION SEARCH / 1. pick an index… 3. if not, ask if L[i] is
larger or smaller than e…” (nie ma w top 5).

**Wyżej:** [1] `Lec3.pdf#p3` – „TODAY / … bisection method”; [2], [3], [5] slajdy „BISECTION SEARCH”
z wykładu 3 (zgadywanie pierwiastka sześciennego); [4] `Lec12.pdf#p6` – „USE BISECTION SEARCH: RECAP /
1. Pick an index… 3. If not, ask if L[i] is larger or smaller than e…”.

**Kategoria:** duplikat (+ niejednoznaczne pytanie).

**Uzasadnienie:** [4] to slajd „RECAP” z wykładu 12, który powtarza oczekiwany slajd słowo w słowo
(i ma czystszy tekst) – odpowiedź jest w kontekście, tylko z innego wykładu. Oczekiwany slajd ma
rozsypany przez parsowanie tekst („4. L e … depending on answer, search leY or right half of for”),
co obniża jego wynik. Do tego „bisection” występuje w dwóch znaczeniach: w wykładzie 3 to metoda
bisekcji do szukania pierwiastka, w wykładach 11–12 – wyszukiwanie binarne na liście; pytanie nie
mówi, o które chodzi, więc trzy slajdy z wykładu 3 też do niego pasują.

### 21. `mit-6-0001/MIT6_0001F16_Lec11.pdf:easy-4`

recall@1/3/5 = 0 / 0 / 1, MRR 0,2

**Pytanie:** When can a loop be of constant complexity?

**Oczekiwane źródło:** `Lec11.pdf#p8` – „CONSTANT COMPLEXITY / … can have loops or recursive calls, but
ONLY IF number of iterations or calls independent of size of input” (trafione na [5]).

**Wyżej:** [1] `Lec10#p26` – „LINEAR COMPLEXITY / Simple iterative loop algorithms are typically
linear”; [2] `Lec10#p31` – „LINEAR COMPLEXITY / complexity often depends on number of iterations”
+ `fact_iter`; [3] `Lec10#p32` – „NESTED LOOPS / simple loops are linear in complexity”; [4]
`Lec10#p38` – „have seen examples of loops, and nested loops… linear and quadratic complexity”.

**Kategoria:** exact.

**Uzasadnienie:** wszystkie slajdy wyżej mówią o pętlach i złożoności, ale o złożoności liniowej –
czyli o czymś innym (to nie duplikaty ani sąsiedzi; [1]–[4] są z innego wykładu). Pytanie i te slajdy
różnią się jednym słowem rozstrzygającym: „constant” vs „linear”. Dla embeddingu „constant complexity
of a loop” i „linear complexity of a loop” to prawie to samo (wyniki 0,679–0,696); wyszukiwanie
leksykalne nagrodziłoby rzadkie w korpusie słowo „constant” razem z „loop”. Dodatkowo w oczekiwanym
slajdzie parsowanie zepsuło „iterations” („itera;ons”), więc to słowo pasuje tylko w slajdach
z wykładu 10 (tam ligatura zamieniła się w „A”, ale „loop” zostało).

### 22. `mit-6-0001/MIT6_0001F16_Lec12.pdf:easy-2`

recall@1/3/5 = 0 / 1 / 1, MRR 0,5

**Pytanie:** When is using binary search is a better approach than linear search?

**Oczekiwane źródło:** `Lec12.pdf#p9` – „SEARCHING A SORTED LIST / using linear search… O(n) / using
binary search… O(log n) / assumes the list is sorted!” (trafione na [2], różnica 0,003).

**Wyżej:** [1] `Lec12.pdf#p3` – „SEARCHING ALGORITHMS / linear search… list does not have to be sorted /
bisection search – list MUST be sorted to give correct answer”.

**Kategoria:** duplikat.

**Uzasadnienie:** [1] zawiera tę samą informację, której wymaga odpowiedź (wyszukiwanie binarne
wymaga posortowanej listy, liniowe nie), tylko w formie podsumowania algorytmów wyszukiwania.
Wyniki są niemal równe (0,690 vs 0,687), a oba slajdy są w kontekście. Przy okazji: slajd [1] mówi
„bisection search”, a pytanie – „binary search”; ten sam algorytm ma w wykładach dwie nazwy.

### 23. `mit-6-0001/MIT6_0001F16_Lec12.pdf:easy-4`

recall@1/3/5 = 0 / 1 / 1, MRR 0,33

**Pytanie:** What are the three A's of computational thinking?

**Oczekiwane źródło:** `Lec12.pdf#p36` – „THE THREE A'S OF COMPUTATIONAL THINKING / abstraction… /
automation… / algorithms…” (trafione na [3]).

**Wyżej:** [1] `Lec12.pdf#p35` – poprzedni slajd: „WHAT DO COMPUTER SCIENTISTS DO? / they think
computationally – abstractions, algorithms, automated execution / just like the three r's…”; [2]
`agentic-coding.md#What to watch out for` – 126 znaków: „…Computational thinking is still valuable.”

**Kategoria:** duplikat.

**Uzasadnienie:** [1] wymienia te same trzy pojęcia (abstractions, algorithms, automated execution)
i ma nawiązanie do „three r's”, więc zawiera odpowiedź – to slajd, który zapowiada następny. [2]
trafia przez dosłowną frazę „computational thinking” w krótkim chunku. W oczekiwanym slajdzie
parsowanie zepsuło właśnie słowa odpowiedzi („abstracAon”, „automaAon”), a na końcu chunka są
podpisy z diagramu z innego slajdu („Person, MITPerson, Student…”), co rozmywa jego embedding.

### 24. `mit-6-0001/MIT6_0001F16_Lec2.pdf:multi-1`

recall@1/3/5 = 0,5 / 0,5 / 0,5, MRR 1

**Pytanie:** How does Python know which statements belong to a block of code, and what is the body of
the for loop that prints numbers from 0 to 4 in the lecture's example?

**Oczekiwane źródła:** `Lec2.pdf#p12` – „INDENTATION… how you denote blocks of code” (trafione na [1]),
`Lec2.pdf#p18` – „CONTROL FLOW: while and for LOOPS / … for n in range(5): print(n)” (nie ma w top 5).

**Wyżej (zamiast brakującego):** [2] `Lec4#p27` – „HARDER SCOPE EXAMPLE / PythonTutor…”; [3] slajd
tytułowy wykładu 2; [4] `Lec2#p22` – `break` w pętli `for i in range(5, 11, 2)`; [5] `Lec2#p17` –
pętla `while` z „Lost Forest”.

**Kategoria:** parafraza.

**Uzasadnienie:** pytanie opisuje kod słowami („the for loop that prints numbers from 0 to 4”),
a slajd zawiera sam kod (`for n in range(5): print(n)`) – ta sama informacja w innym „języku”.
Liczb 0 i 4 nie ma w slajdzie, a „range(5)” nie ma w pytaniu. Slajd zawiera słowa „while and for
LOOPS” i „iterate through numbers in a sequence”, ale wynik pozostałych kandydatów jest niski
(0,558–0,581), co pokazuje, że żaden fragment nie pasuje dobrze do drugiej części pytania.
Dodatkowo pytanie jest dwuczęściowe, a pierwsza część (wcięcia) dominuje wektor.

### 25. `mit-6-0001/MIT6_0001F16_Lec4.pdf:multi-1`

recall@1/3/5 = 0 / 0 / 0, MRR 0

**Pytanie:** What two ideas are explained in the slides using projector example?

**Oczekiwane źródła:** `Lec4.pdf#p6` – „EXAMPLE – PROJECTOR… ABSTRACTION IDEA”, `Lec4.pdf#p7` –
„EXAMPLE – PROJECTOR… DECOMPOSITION IDEA” (oba poza top 5).

**Wyżej:** pięć slajdów tytułowych (`Lec4#p1` „DECOMPOSITION, ABSTRACTION, FUNCTIONS”, `Lec2#p1`,
`Lec11#p1`, `Lec10#p1`, `Lec1#p1`), każdy z dopiskiem „(download slides and .py files and follow
along!)”; wyniki 0,519–0,541.

**Kategoria:** exact (+ boilerplate slajdów tytułowych).

**Uzasadnienie:** jedynym słowem, które jednoznacznie wskazuje odpowiedź, jest „projector” – występuje
w nagłówku obu oczekiwanych slajdów („EXAMPLE – PROJECTOR”) i nigdzie indziej. Embedding go nie
wykorzystał: najbliżej pytania wypadły slajdy tytułowe, które pasują przez meta-słowo „slides”
(„download slides”). Wszystkie wyniki są niskie (< 0,55), czyli embedding nie znalazł niczego
naprawdę podobnego. Wyszukiwanie leksykalne (BM25) po słowie „projector” znalazłoby oba slajdy.
Ciekawostka: [1] to slajd tytułowy właściwego wykładu, którego tytuł zawiera obie odpowiedzi.

### 26. `mit-6-0001/MIT6_0001F16_Lec5.pdf:easy-1`

recall@1/3/5 = 0 / 1 / 1, MRR 0,5

**Pytanie:** Does sorted(x) mutate x?

**Oczekiwane źródło:** `Lec5.pdf#p15` – „OTHER LIST OPERATIONS / … sorted(L) returns sorted list, does
not mutate L” (trafione na [2]).

**Wyżej:** [1] `Lec5.pdf#p21` – „SORTING LISTS / calling sort() mutates the list, returns nothing /
calling sorted() does not mutate list, must assign result to a variable”.

**Kategoria:** duplikat.

**Uzasadnienie:** ta sama informacja („sorted() nie modyfikuje listy”) jest na dwóch slajdach tego
samego wykładu – na p15 w przeglądzie operacji na listach, na p21 w osobnym slajdzie o sortowaniu.
[1] jest nawet bardziej bezpośredni (cały slajd o tym), więc zasłużenie wygrywa. Oba w kontekście.

### 27. `mit-6-0001/MIT6_0001F16_Lec5.pdf:easy-3`

recall@1/3/5 = 0 / 1 / 1, MRR 0,5

**Pytanie:** Is it possible to iterate over tuples?

**Oczekiwane źródło:** `Lec5.pdf#p6` – „MANIPULATING TUPLES / can iterate over tuples” + funkcja
`get_data` i podpisy z rysunku (trafione na [2]).

**Wyżej:** [1] `Lec6.pdf#p47` – „DICTIONARY OPERATIONS / get an iterable that acts like a tuple of all
keys… values”.

**Kategoria:** inne – rozmycie (jedno zdanie odpowiedzi w chunku pełnym kodu).

**Uzasadnienie:** odpowiedź jest w oczekiwanym slajdzie niemal dosłownie („can iterate over tuples”),
więc to nie parafraza. Ten wiersz to jednak ok. 1/10 chunka – reszta to kod `get_data` i podpisy
rysunku („aTuple:(( ),( ),( ))”, „? ? ?”), które przesuwają wektor chunka w stronę kodu. [1] wygrywa
przez słowa „iterable” i „tuple”, choć mówi o słownikach – to inna informacja, nie duplikat. Różnica
wyników jest mała (0,608 vs 0,593). Wyszukiwanie leksykalne wyraźnie premiowałoby frazę „iterate over
tuples”, więc to też kandydat do poprawy przez BM25.

### 28. `mit-6-0001/MIT6_0001F16_Lec6.pdf:multi-1`

recall@1/3/5 = 0,5 / 0,5 / 0,5, MRR 1

**Pytanie:** In the example of recursive multiplication that is used for explaining the relevance of
induction in coding the addition step guarantees correctness for size b. What plays that role in
recursive factorial?

**Oczekiwane źródła:** `Lec6.pdf#p17` – „RELEVANCE TO CODE? / … by the addition step…” (trafione na
[1]), `Lec6.pdf#p10` – „FACTORIAL / … return n*factorial(n-1)” (nie ma w top 5).

**Wyżej (zamiast brakującego):** [2] `Lec6#p14` – „INDUCTIVE REASONING” z `mult`; [3] `Lec6#p54` –
rekurencyjny Fibonacci; [4] `Lec6#p16` – „EXAMPLE OF INDUCTION” (dowód sumy); [5] `Lec11#p22` –
„O() FOR RECURSIVE FACTORIAL / … return n*fact_recur(n – 1)”.

**Kategoria:** inne – pytanie dwuetapowe (analogia) (+ duplikat na [5]).

**Uzasadnienie:** pytanie opisuje szczegółowo przykład z mnożeniem i indukcją, a o silni wspomina
jednym słowem na końcu („recursive factorial”). Wektor pytania pasuje więc do slajdów o indukcji
i `mult` ([1], [2], [4]), a nie do slajdu z silnią. To pytanie przez analogię – najpierw trzeba
zrozumieć rolę kroku w `mult`, potem znaleźć odpowiednik w silni. Informację z brakującego slajdu
(krok rekurencyjny `n*fact(n-1)`) zawiera jednak [5] z wykładu 11 – to duplikat, tylko poza
kontekstem modelu (model widzi top 4). W slajdach z wykładu 6 parsowanie zamieniło „ti” na „S”
(„addiSon”, „inducSon”), czyli dokładnie słowa z pytania.

### 29. `mit-6-0001/MIT6_0001F16_Lec7.pdf:easy-3`

recall@1/3/5 = 0 / 1 / 1, MRR 0,5

**Pytanie:** How tests are designed when using glass box approach?

**Oczekiwane źródło:** `Lec7.pdf#p7` – „TESTING APPROACHES / … black box testing – explore paths
through specification / glass box testing – explore paths through code” (trafione na [2]).

**Wyżej:** [1] `Lec7.pdf#p10` – „GLASS BOX TESTING / use code directly to guide design of test cases /
called path-complete if every potential path through code is tested at least once…”.

**Kategoria:** duplikat.

**Uzasadnienie:** [1] to slajd poświęcony w całości glass box testing i zawiera tę samą informację
co oczekiwany (testy prowadzone ścieżkami przez kod), a do tego słowa z pytania („design of test
cases”). Oczekiwany slajd p7 to przegląd kilku podejść, w którym glass box jest jednym z punktów.
Retrieval zadziałał dobrze – [1] to lepsze źródło. Wyniki obu są niskie (0,53 i 0,50), bo pytanie
ma błąd gramatyczny i ogólne sformułowanie.

### 30. `mit-6-0001/MIT6_0001F16_Lec7.pdf:multi-1`

recall@1/3/5 = 0 / 0 / 0, MRR 0

**Pytanie:** What should my function do when the user passes bad input, and why not just return an
error value?

**Oczekiwane źródła:** `Lec7.pdf#p34` – „WHERE TO USE ASSERTIONS? / … raise exceptions if users supplies
bad data input”, `Lec7.pdf#p23` – „WHAT TO DO WITH EXCEPTIONS? / … return an "error" value – what value
to choose? complicates code…” (oba poza top 5).

**Wyżej:** [1] `Lec2#p6` – „INPUT/OUTPUT: input("") / user types in something…”; [2] `Lec10#p12` –
„NEED TO CHOOSE WHICH INPUT TO USE TO EVALUATE A FUNCTION”; [3] `Lec7#p24` – „EXCEPTIONS AS CONTROL
FLOW / don't return special values when an error occurred… instead, raise an exception”; [4] sam
nagłówek `# What to watch out for`; [5] `agentic-coding.md` (praca z agentem).

**Kategoria:** parafraza (+ duplikat/sąsiad na [3]).

**Uzasadnienie:** pytanie jest napisane językiem praktyka („my function”, „user passes bad input”,
„return an error value”), a slajdy – językiem wykładu o wyjątkach („exceptions”, „assertions”,
„fail silently”, „signal error condition”). Słowo „exception” w pytaniu w ogóle nie pada. Embedding
łapie więc powierzchowne słowa: „input” i „user” ściągają slajd o funkcji `input()` ([1]) i slajd
o rozmiarze wejścia ([2]) – inne znaczenie tego samego słowa. Wyniki są niskie (0,50–0,54).
Odpowiedź częściowo jest jednak w kontekście: [3] to slajd sąsiadujący z p23, który powtarza jego
wniosek („don't return special values… raise an exception”).

### 31. `mit-6-0001/MIT6_0001F16_Lec8.pdf:easy-1`

recall@1/3/5 = 0 / 0 / 0, MRR 0

**Pytanie:** What are the two ways of using a class method with parameter "self"?

**Oczekiwane źródło:** `Lec8.pdf#p14` – „HOW TO USE A METHOD / … conventional way: c.distance(zero) /
equivalent to: Coordinate.distance(c, zero)” (nie ma w top 5).

**Wyżej:** [1] `Lec8#p12` – „WHAT IS A METHOD? / Python always passes the object as the first
argument… convention is to use self”; [2] `Lec8#p13` – „DEFINE A METHOD FOR THE Coordinate CLASS”
(definicja `distance(self, other)`); [3] `Lec8#p11` – tworzenie instancji; [5] `Lec8#p10` –
`__init__`; [4] `Lec9#p4` – klasa vs instancja.

**Kategoria:** sąsiedzi.

**Uzasadnienie:** cztery z pięciu pozycji to slajdy bezpośrednio poprzedzające oczekiwany (p10–p13),
które budują ten sam przykład `Coordinate`: p12 wyjaśnia `self`, p13 definiuje `distance`, a dopiero
p14 pokazuje dwa sposoby wywołania. Pytanie zawiera słowa z wcześniejszych slajdów („method”,
„self”), a oczekiwany slajd to głównie kod z hasłami „conventional way” i „equivalent to” (bez słowa
„two ways” ani „self” w opisie). Klasyczny układ „definicja na jednym slajdzie, użycie na następnym”.
p14 sam zawiera odpowiedź, więc lepszym rozwiązaniem niż dołączanie sąsiadów jest reranking
(o ile p14 jest w szerszej puli kandydatów).

### 32. `mit-6-0001/MIT6_0001F16_Lec8.pdf:easy-3`

recall@1/3/5 = 0 / 1 / 1, MRR 0,5

**Pytanie:** What attributes did fractions class example have?

**Oczekiwane źródło:** `Lec8.pdf#p19` – „EXAMPLE: FRACTIONS / … internal representation is two
integers – numerator, denominator” (trafione na [2]).

**Wyżej:** [1] `Lec9.pdf#p2` – „LAST TIME / abstract data types through classes / Coordinate example /
Fraction example / … TODAY”.

**Kategoria:** parafraza (+ slajd-podsumowanie poprzedniego wykładu).

**Uzasadnienie:** pytanie mówi „attributes”, a slajd – „internal representation is two integers”;
słowo „attribute” w nim nie pada. Do tego [1] to slajd „LAST TIME”, czyli lista haseł z poprzedniego
wykładu, w której jest dosłownie „Fraction example” i „classes” – krótka lista haseł pasuje do wielu
pytań, ale nie zawiera odpowiedzi. To nie duplikat (nie ma w nim atrybutów). Odpowiedź jest
w kontekście na [2].

### 33. `mit-6-0001/MIT6_0001F16_Lec8.pdf:multi-1`

recall@1/3/5 = 0,5 / 0,5 / 0,5, MRR 1

**Pytanie:** What are the two parts of an object's data abstraction, and what are they for a Python
list?

**Oczekiwane źródła:** `Lec8.pdf#p4` – „WHAT ARE OBJECTS? / (1) an internal representation… (2) an
interface…” (trafione na [1]), `Lec8.pdf#p5` – „how are lists represented internally? linked list of
cells / how to manipulate lists? L[i], L[i:j], +…” (nie ma w top 5).

**Wyżej (zamiast brakującego):** [2] `Lec9#p25` – „OBJECT ORIENTED PROGRAMMING”; [3] `Lec8#p20` – „THE
POWER OF OOP”; [4] `Lec5#p11` – `L.append`, „lists are Python objects”; [5] `Lec8#p2` – „OBJECTS”.

**Kategoria:** sąsiedzi.

**Uzasadnienie:** p5 to bezpośrednia kontynuacja p4: p4 podaje ogólną zasadę (dwie części abstrakcji),
p5 – przykład dla listy. Slajd p5 nie ma nagłówka (zaczyna się od „how are lists represented
internally?”), więc bez p4 nie wiadomo, że mówi o abstrakcji danych. Pytanie trafia w p4, a miejsce
p5 zajmują ogólne slajdy o obiektach i OOP. Klasyczny przypadek „zasada na jednym slajdzie,
przykład na następnym”. Tu pomoże dołączanie sąsiadów (p4 jest na [1]) albo tytuł poprzedniego
slajdu w chunku; reranking mniej, bo oceniałby p5 bez kontekstu p4.

### 34. `mit-6-0001/MIT6_0001F16_Lec9.pdf:easy-2`

recall@1/3/5 = 0 / 1 / 1, MRR 0,33

**Pytanie:** What does a class that inherits get?

**Oczekiwane źródło:** `Lec9.pdf#p15` – „HIERARCHIES / parent class (superclass) / child class
(subclass) – inherits all data and behaviors of parent class…” (trafione na [3]).

**Wyżej:** [1] `Lec9#p2` – „LAST TIME / … inheritance / TODAY”; [2] `Lec9#p1` – slajd tytułowy
„PYTHON CLASSES and INHERITANCE (download slides…)”.

**Kategoria:** inne – chunki bez treści (slajd tytułowy i lista haseł).

**Uzasadnienie:** dwa pierwsze chunki zawierają tylko słowa „classes” i „inheritance” (tytuł
wykładu i spis tematów) – pasują do każdego pytania o dziedziczenie, ale nic nie wyjaśniają.
Oczekiwany slajd mówi prawie to samo co pytanie („inherits all data and behaviors of parent class”),
ale parsowanie PDF przemieszało jego tekst z podpisami diagramu („Animal / Cat Rabbit / … inherits
all data Person and behaviors of…”), co osłabia jego embedding.

### 35. `mit-6-0001/MIT6_0001F16_Lec9.pdf:easy-3`

recall@1/3/5 = 0 / 1 / 1, MRR 0,5

**Pytanie:** What notation is used to get class attributes?

**Oczekiwane źródło:** `Lec9.pdf#p10` – „AN INSTANCE and DOT NOTATION (RECAP) / dot notation used to
access attributes…” (trafione na [2], różnica 0,005).

**Wyżej:** [1] `Lec9.pdf#p12` – „PYTHON NOT GREAT AT INFORMATION HIDING / allows you to access data
from outside class definition: print(a.age)…”.

**Kategoria:** sąsiedzi.

**Uzasadnienie:** p10–p12 to ciąg slajdów o dostępie do atrybutów obiektu `Animal` (p10 – notacja
z kropką, p11 – ukrywanie informacji, p12 – Python na to pozwala). [1] używa notacji z kropką
w kodzie (`a.age`), ale jej nie nazywa – mówi o tym samym, nie podając odpowiedzi. Wyniki są niemal
równe; odpowiedź jest w kontekście. To czysty problem kolejności – pasuje do rerankingu,
dołączanie sąsiadów nic tu nie da.

### 36. `mit-6-0001/MIT6_0001F16_Lec9.pdf:multi-1`

recall@1/3/5 = 0,5 / 0,5 / 0,5, MRR 1

**Pytanie:** Values of what kind of attributes change and of what kind do not change between two
instances of the same class?

**Oczekiwane źródła:** `Lec9.pdf#p4` – „data attribute values vary between instances” (trafione na [1]
i [2]), `Lec9.pdf#p7` – „GROUPS OF OBJECTS HAVE ATTRIBUTES (RECAP) / data attributes… / procedural
attributes…” (nie ma w top 5).

**Wyżej (zamiast brakującego):** [2] drugi chunk tego samego slajdu p4 (nakłada się z [1]); [3]
`Lec8#p9` – „WHAT ARE ATTRIBUTES? / data attributes… / methods (procedural attributes)…”.

**Kategoria:** duplikat.

**Uzasadnienie:** p7 jest oznaczony jako „RECAP” – powtarza slajd `Lec8#p9` z poprzedniego wykładu
(podział na atrybuty danych i proceduralne), który jest na [3]. Informacja z brakującego źródła jest
więc w kontekście, tylko z innej kopii. Dodatkowo slajd p4 zajmuje dwie pozycje, bo jest dłuższy niż
600 znaków i jego dwa chunki nakładają się (overlap) – to też duplikat, który zabiera miejsce.
