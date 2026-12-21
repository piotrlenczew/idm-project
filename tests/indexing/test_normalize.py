from collections import Counter

from rag.indexing.normalize import (
    basic_clean,
    fix_ligatures,
    join_split_words,
    learn_ligature_map,
    ligature_changes,
    word_counts,
)


def normalize(text: str) -> str:
    """Jak ingest: czyszczenie, potem sklejanie ze słownikiem z tego samego tekstu."""
    cleaned = basic_clean(text)
    return join_split_words(cleaned, word_counts(cleaned))


def test_basic_clean_ligatures_hyphenation_whitespace():
    assert basic_clean("ﬁzyka  i kształ-\ncenie") == "fizyka i kształcenie"


def test_join_when_joined_form_exists_in_corpus():
    corpus = "Dziekan decyduje. Wniosek do dziekana. Decyzja dzi ekana jest ostateczna."
    assert "decyzja dziekana" in normalize(corpus).lower()


def test_join_by_stem_when_inflected_form_missing():
    # "ustawę" nie występuje w korpusie, ale rdzeń "ustaw" – tak (ustawa, ustawy, ustawie).
    corpus = "Ustawa mówi. Zgodnie z ustawy. W ustawie jest. Ustawa - Usta wę z dnia 27 lipca."
    assert "Ustawę z dnia" in normalize(corpus)


def test_does_not_join_real_neighbouring_words():
    corpus = "studia niestacjonarne " * 3 + "studianiestacjonarne"
    text = "studia niestacjonarne trwają dłużej"
    assert join_split_words(text, word_counts(corpus)) == text


def test_does_not_join_standalone_short_words():
    corpus = "w ramach programu " * 5 + "wramach"
    assert join_split_words("w ramach", word_counts(corpus)) == "w ramach"


def test_letter_spaced_text_is_joined():
    assert basic_clean("nie krócej niż 6 t y g o d n i , a") == "nie krócej niż 6 tygodni , a"
    assert basic_clean("i w z") == "i w z"  # krótkie ciągi zostają


def test_letter_spaced_line_with_double_space_word_gaps():
    line = (
        "cz a s i e  ( s e m e s t rz e  l u b  r o k u  a k a d e m i c k i m ) ,  p o  k t ó ry m"
    )
    assert basic_clean(line) == "czasie (semestrze lub roku akademickim), po którym"


def test_normal_line_is_not_treated_as_letter_spaced():
    line = "Student ma  prawo do  jednego egzaminu  poprawkowego w sesji."
    assert basic_clean(line) == "Student ma prawo do jednego egzaminu poprawkowego w sesji."


def test_hyphenation_with_space_before_dash():
    assert (
        basic_clean("jednostek organi -\nzacyjnych Uczelni") == "jednostek organizacyjnych Uczelni"
    )
    assert basic_clean("od 3,49 -\nDostateczny") == "od 3,49 -\nDostateczny"


def test_letter_spaced_line_keeps_leading_enumerator():
    line = "5. W  p r o g r a m i e  s t u d i ó w  w  j ę z y k u  p o l s k i m"
    assert basic_clean(line) == "5. W programie studiów w języku polskim"


# --------------------------------------------------------------------------- zepsute ligatury

LIGATURE_VOCAB = Counter(
    {w: 1 for w in ("operations", "function", "notation", "after", "left", "time", "the", "sort")}
)


def test_learn_ligature_map_finds_replacement_chars():
    text = "operaAons on a funcAon, notaAon over Ame; a_er le_ and a_er, merge_sort"
    # „A” → ti: 4 dowody; „_” → ft: tylko 3 (a_er ×2, le_) – też wystarczy.
    assert learn_ligature_map(text, LIGATURE_VOCAB) == {"A": "ti", "_": "ft"}


def test_learn_ligature_map_needs_enough_evidence():
    assert learn_ligature_map("operaAons and funcAon", LIGATURE_VOCAB) == {}


def test_fix_ligatures_uses_vocabulary_and_inner_rule():
    mapping = {"A": "ti", "_": "ft", "!": "ti"}
    text = "FuncAon: operaAons a_er memoizaAon. A list, merge_sort, break! genSubsets myDict"
    assert fix_ligatures(text, mapping, LIGATURE_VOCAB) == (
        # ze słownika: Function, operations, after; reguła bez słownika: memoization
        "Function: operations after memoization. "
        # bez zmian: przedimek „A”, identyfikator, interpunkcja, camelCase
        "A list, merge_sort, break! genSubsets myDict"
    )


def test_fix_ligatures_unsafe_chars_need_vocabulary():
    # „_” i „!” zamieniamy tylko na słowo ze słownika (nie ma reguły bez słownika).
    assert fix_ligatures("bisect_ x_str", {"_": "ft"}, LIGATURE_VOCAB) == "bisect_ x_str"


def test_ligature_changes_lists_replacements():
    changes = ligature_changes("Ame and Ame, operaAons", {"A": "ti"}, LIGATURE_VOCAB)
    assert changes == Counter({("Ame", "time"): 2, ("operaAons", "operations"): 1})


def test_fix_ligatures_without_mapping_is_noop():
    assert fix_ligatures("operaAons", {}, LIGATURE_VOCAB) == "operaAons"
