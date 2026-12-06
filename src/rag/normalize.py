"""Normalizacja tekstu po ekstrakcji z PDF.

Ekstrakcja tekstu z PDF jest stratna: pojawiają się ligatury, łamanie wyrazów na końcu linii,
podwójne spacje, a czasem spacje WEWNĄTRZ słów (np. "Usta wę", "term inami") – wynik tego,
jak PDF pozycjonuje pojedyncze glify. Takie artefakty psują zarówno embeddingi, jak i BM25,
więc naprawiamy je przed chunkingiem.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter, defaultdict

LIGATURES = {"ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", "ﬃ": "ffi", "ﬄ": "ffl"}

# Słowo = litery (w tym polskie znaki). Cyfr i interpunkcji nie sklejamy.
_WORD = re.compile(r"[^\W\d_]+", re.UNICODE)
# Fragment liter + spacja, po których następuje kolejny fragment liter (kandydat na rozbite
# słowo). Prawy fragment jest w lookahead, żeby nie „zjadał” go mecz poprzedniej pary.
_SPLIT_PAIR = re.compile(r"\b([^\W\d_]+) (?=([^\W\d_]+)\b)", re.UNICODE)

# Krótkie polskie słowa, które są samodzielne – nigdy nie doklejamy ich do sąsiada.
# fmt: off
_STANDALONE = {
    "a", "i", "o", "u", "w", "z", "we", "ze", "na", "do", "od", "po", "za", "przy", "nie",
    "się", "lub", "albo", "oraz", "jest", "są", "to", "ten", "ta", "jak", "ich", "go",
    "dla", "pod", "nad", "przez", "być", "ma", "mają", "może", "mogą", "tym", "tej", "też",
    "już", "gdy", "czy", "jej", "nr", "pkt", "ust", "lit", "art", "dni", "rok", "ani", "bez",
    "co", "je", "jako", "aby", "tak", "lat", "dnia", "roku", "lecz", "tylko",
}
# fmt: on

_LETTER_SPACED = re.compile(r"\b(?:[^\W\d_] ){3,}[^\W\d_]\b", re.UNICODE)
_PREFIX_LEN = 5


def _frequent_prefixes(vocab: Counter[str]) -> set[str]:
    """Rdzenie (pierwsze 5 liter), które łącznie, we wszystkich formach, występują ≥ 3 razy."""
    stems: Counter[str] = Counter()
    for word, count in vocab.items():
        if len(word) >= _PREFIX_LEN:
            stems[word[:_PREFIX_LEN]] += count
    return {stem for stem, count in stems.items() if count >= 3}


def fix_letter_spaced_line(line: str) -> str:
    """Naprawia linię wyjustowaną rozstrzelonymi literami.

    Przykład z PDF: "cz a s i e  ( s e m e s t rz e  l u b  r o k u" – w takich liniach
    granicą słów są PODWÓJNE spacje, a pojedyncze spacje rozdzielają litery jednego słowa.
    Rozpoznajemy je po tym, że większość „słów” ma 1–2 znaki, i sklejamy litery w słowa.
    """
    tokens = line.split()
    if len(tokens) < 8 or line.count("  ") < 3:
        return line
    if sum(len(t) <= 2 for t in tokens) / len(tokens) < 0.7:
        return line
    # Numer ustępu/punktu na początku linii („5. ”, „3) ”) zostawiamy osobno.
    enumerator = re.match(r"^\s*(\d+[a-z]?[.)])\s+", line)
    prefix = enumerator.group(1) + " " if enumerator else ""
    rest = line[enumerator.end() :] if enumerator else line
    words = [w.replace(" ", "") for w in re.split(r" {2,}", rest.strip())]
    return prefix + " ".join(w for w in words if w)


def basic_clean(text: str) -> str:
    """Normalizacja Unicode, ligatury, łamanie wyrazów i zbędne spacje."""
    text = unicodedata.normalize("NFC", text)
    for lig, repl in LIGATURES.items():
        text = text.replace(lig, repl)
    text = text.replace(" ", " ").replace("­", "")  # twarda spacja, miękki dywiz
    # Najpierw linie rozstrzelone (zanim sklejanie dywizów połączy je z następną linią).
    text = text.replace("\t", " ")
    text = "\n".join(fix_letter_spaced_line(line) for line in text.split("\n"))
    # "kształ-\ncenia", "organi -\nzacyjnych" -> jedno słowo (dywiz na końcu linii przed małą literą)
    text = re.sub(r"(\w) ?-\n(?=[a-ząćęłńóśźż])", r"\1", text)
    text = re.sub(r"[ ]+", " ", text)
    # Druk rozstrzelony: "t y g o d n i" -> "tygodni" (≥ 4 pojedyncze litery pod rząd).
    text = _LETTER_SPACED.sub(lambda m: m.group(0).replace(" ", ""), text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def word_counts(text: str) -> Counter[str]:
    """Licznik słów (lowercase) – używany jako „słownik” dokumentu."""
    return Counter(w.lower() for w in _WORD.findall(text))


def join_split_words(text: str, vocab: Counter[str]) -> str:
    """Skleja słowa rozbite spacją, korzystając ze słownika zbudowanego z samego korpusu.

    Heurystyka: "Usta wę" zamieniamy na "Ustawę", jeżeli forma sklejona ("ustawę") występuje
    gdzieś w korpusie, a przynajmniej jeden z fragmentów NIE jest samodzielnym słowem
    (występuje rzadziej niż forma sklejona i nie jest na liście krótkich słów).
    Nie potrzebujemy zewnętrznego słownika – dokument „naprawia się” sam sobą.

    Args:
        text: tekst po `basic_clean`.
        vocab: licznik słów z całego dokumentu (`word_counts`).
    """
    prefixes = _frequent_prefixes(vocab)

    def is_standalone(fragment: str, joined_count: int) -> bool:
        f = fragment.lower()
        return f in _STANDALONE or vocab.get(f, 0) > joined_count

    def is_orphan(fragment: str, max_count: int) -> bool:
        """Fragment, który (prawie) nigdy nie występuje jako samodzielne słowo."""
        f = fragment.lower()
        return f not in _STANDALONE and vocab.get(f, 0) <= max_count

    def repl(match: re.Match[str]) -> str:
        """Zwraca lewy fragment bez spacji (sklejenie) albo bez zmian."""
        left, right = match.group(1), match.group(2)
        joined = left + right
        joined_count = vocab.get(joined.lower(), 0)
        if joined_count > 0:
            # Reguła 1: forma sklejona istnieje w korpusie.
            if is_standalone(left, joined_count) and is_standalone(right, joined_count):
                return match.group(0)
            return left
        # Reguła 2: forma sklejona nie występuje (inna końcówka fleksyjna, np. "ustawę" vs
        # "ustawy"). Sklejamy tylko, gdy spacja przecina rdzeń częstego słowa: lewy fragment
        # jest krótszy niż rdzeń ("Usta|wę" -> rdzeń "ustaw"), oba fragmenty są
        # „sierotami”, a rdzeń sklejonego słowa występuje w korpusie ("ustawa", "ustawy").
        if (
            len(left) < _PREFIX_LEN
            and is_orphan(left, max_count=5)
            and is_orphan(right, max_count=1)
            and joined.lower()[:_PREFIX_LEN] in prefixes
        ):
            return left
        return match.group(0)

    # Dwa przebiegi: łapie też słowa rozbite na 3 części ("kształ cen ia").
    for _ in range(2):
        text = _SPLIT_PAIR.sub(repl, text)
    return text


# --------------------------------------------------------------------------- zepsute ligatury
#
# Część PDF-ów (np. slajdy z PowerPointa zapisane przez Quartz na macOS) ma błędną tabelę
# ToUnicode: glif ligatury „ti” albo „ft” jest opisany jako zwykły znak – „A”, „S”, „;”, „_”…
# („operaAons”, „exponen;al”, „a_er”). Każda biblioteka czytająca ToUnicode dostaje ten sam błąd,
# więc naprawiamy tekst. Znak zastępczy zależy od fontu, dlatego mapowanie „znak → ligatura”
# uczymy osobno dla każdego pliku, na słowniku z całego korpusu.

LIGATURE_CANDIDATES = ("ti", "ft", "tt", "fi", "fl", "ff", "ffi", "ffl")
# Minimalna liczba różnych dowodów (słów naprawionych do słowa ze słownika), żeby przyjąć mapowanie.
_MIN_LIGATURE_HITS = 3
# Znaki, które poza ligaturami są też zwykłym tekstem lub kodem (`merge_sort`, `break!`) –
# zamieniamy je tylko wtedy, gdy wynik jest w słowniku.
_UNSAFE_LIGATURE_CHARS = {"_", "!"}
# Kandydat do uczenia: słowo z małych liter z jednym nietypowym znakiem (także na brzegu).
_LIGATURE_CANDIDATE = re.compile(r"(?<![\w;!])([a-z]*)([^a-z\s\d])([a-z]*)(?![\w;!])")


def learn_ligature_map(text: str, vocab: Counter[str]) -> dict[str, str]:
    """Uczy, które znaki w tym dokumencie zastępują ligatury (np. `{"A": "ti", "_": "ft"}`).

    Dla każdego nietypowego znaku w słowie z małych liter sprawdza, która ligatura zamienia słowo
    w słowo ze słownika korpusu (`operaAons` → `operations`). Mapowanie przyjmujemy, gdy ta sama
    ligatura wygrywa w co najmniej `_MIN_LIGATURE_HITS` wystąpieniach.

    Args:
        text: tekst całego dokumentu po `basic_clean`.
        vocab: licznik słów (lowercase) z całego korpusu (`word_counts`).
    """
    hits: defaultdict[str, Counter[str]] = defaultdict(Counter)
    for match in _LIGATURE_CANDIDATE.finditer(text):
        before, char, after = match.groups()
        if len(before) + len(after) < 2:
            continue
        for ligature in LIGATURE_CANDIDATES:
            if vocab.get(before + ligature + after, 0) > 0:
                hits[char][ligature] += 1
    mapping = {}
    for char, counts in hits.items():
        ligature, count = counts.most_common(1)[0]
        if count >= _MIN_LIGATURE_HITS:
            mapping[char] = ligature
    return mapping


def _fix_ligature_token(token: str, mapping: dict[str, str], vocab: Counter[str]) -> str:
    """Naprawia jedno słowo albo zwraca je bez zmian (szczegóły w `fix_ligatures`)."""
    # Pozycje znaków z mapowania (mała litera nigdy nie jest znakiem zastępczym).
    positions = {i for i, c in enumerate(token) if c in mapping and not c.islower()}
    # Co najmniej dwie zwykłe litery – samo „A” (przedimek) zostaje.
    if not positions or len(token) - len(positions) < 2:
        return token
    # Pozostałe znaki muszą być małymi literami (pierwszy może być wielką) – inaczej to raczej
    # camelCase, skrót albo kod.
    for i, c in enumerate(token):
        if i not in positions and not (c.islower() or (i == 0 and c.isupper())):
            return token
    fixed = "".join(mapping[c] if i in positions else c for i, c in enumerate(token))
    if vocab.get(fixed.lower(), 0) > 0:
        return fixed
    # Reguła bez słownika: znak bezpieczny, otoczony z obu stron małymi literami
    # (`memoizaAon`, `sequen;al`) – słowo, którego nie ma nigdzie indziej w korpusie.
    for i in positions:
        inside = 0 < i < len(token) - 1 and token[i - 1].islower() and token[i + 1].islower()
        if not inside or token[i] in _UNSAFE_LIGATURE_CHARS:
            return token
    return fixed


def _ligature_token_pattern(mapping: dict[str, str]) -> re.Pattern[str]:
    """Słowo: litery i znaki zastępcze z mapowania (np. `_` w `a_er`)."""
    extra = "".join(re.escape(c) for c in mapping if not c.isalpha())
    return re.compile(rf"[A-Za-z{extra}]+")


def fix_ligatures(text: str, mapping: dict[str, str], vocab: Counter[str]) -> str:
    """Zamienia znaki zastępcze na ligatury według `mapping` (z `learn_ligature_map`).

    Słowo zmieniamy, gdy:
    - po zamianie jest w słowniku korpusu (`operaAons` → `operations`, `a_er` → `after`), albo
    - każdy znak zastępczy stoi między małymi literami i nie jest `_` ani `!`
      (`memoizaAon` → `memoization`, choć „memoization” nie występuje nigdzie indziej).
    Nie zmieniamy słów z innymi wielkimi literami (camelCase), identyfikatorów (`merge_sort`)
    ani interpunkcji (`break!`).
    """
    if not mapping:
        return text
    pattern = _ligature_token_pattern(mapping)
    return pattern.sub(lambda m: _fix_ligature_token(m.group(0), mapping, vocab), text)


def ligature_changes(
    text: str, mapping: dict[str, str], vocab: Counter[str]
) -> Counter[tuple[str, str]]:
    """Lista zamian, które zrobiłaby `fix_ligatures` (do przeglądu w `scripts/show_blocks.py`)."""
    changes: Counter[tuple[str, str]] = Counter()
    if not mapping:
        return changes
    for match in _ligature_token_pattern(mapping).finditer(text):
        token = match.group(0)
        fixed = _fix_ligature_token(token, mapping, vocab)
        if fixed != token:
            changes[(token, fixed)] += 1
    return changes
