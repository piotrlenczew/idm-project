"""Testy parsowania Markdowna na bloki (bez sieci)."""

from rag.indexing.ingest import load_markdown, source_ids_for


def test_repeated_heading_gets_unique_source_id(tmp_path):
    path = tmp_path / "notes.md"
    path.write_text("# Debugging\n\nIntro.\n\n# Exercises\n\n## Debugging\n\nTask.\n")
    ids = [source_ids_for(b.metadata)[0] for b in load_markdown(path)]
    assert [i.split("#", 1)[1] for i in ids] == ["Debugging", "Exercises", "Debugging (2)"]


def test_normalize_blocks_fixes_ligatures_only_in_pdf_with_vocab():
    from collections import Counter

    from rag.indexing.chunking import Block
    from rag.indexing.ingest import normalize_blocks

    vocab = Counter({"operations": 1, "function": 1, "notation": 1, "time": 1})
    text = "operaAons, funcAon, notaAon, Ame"
    pdf = [Block(text, {"source": "lec.pdf", "page": 1})]
    md = [Block(text, {"source": "notes.md", "section": "S"})]
    assert normalize_blocks(pdf, vocab)[0].text == "operations, function, notation, time"
    assert normalize_blocks(md, vocab)[0].text == text  # Markdown nie ma problemu z ligaturami
    assert normalize_blocks(pdf)[0].text == text  # bez słownika (FIX_PDF_LIGATURES=false)
