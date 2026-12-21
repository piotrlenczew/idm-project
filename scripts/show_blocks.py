"""Pokazuje wynik parsowania dokumentów: bloki (sekcje Markdowna, strony PDF) przed chunkingiem.

Użycie: `uv run python scripts/show_blocks.py [ścieżki...] [--full] [--ligatures]`
Domyślnie czyta `DATA_DIR` z `.env`; bez `--full` pokazuje tylko początek każdego bloku.
`--ligatures` zamiast bloków pokazuje naprawę zepsutych ligatur w PDF-ach (`FIX_PDF_LIGATURES`):
wyuczone mapowanie i wszystkie zamiany. Słownik powstaje z podanych plików, więc podaj cały
korpus (domyślnie `DATA_DIR`), tak jak przy ingeście.
"""

import argparse
from collections import Counter
from pathlib import Path

from rag.config import get_settings
from rag.indexing.ingest import corpus_vocab, discover_files, load_file, source_ids_for
from rag.indexing.normalize import basic_clean, learn_ligature_map, ligature_changes

parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])  # pyright: ignore[reportOptionalMemberAccess]
parser.add_argument("paths", nargs="*", help="pliki lub katalogi")
parser.add_argument("--full", action="store_true", help="pokaż cały tekst bloków")
parser.add_argument("--ligatures", action="store_true", help="pokaż naprawę ligatur w PDF-ach")
args = parser.parse_args()

files = discover_files([Path(p) for p in args.paths or [get_settings().data_dir]])

if args.ligatures:
    loaded = {path: load_file(path) for path in files}
    vocab = corpus_vocab([b for blocks in loaded.values() for b in blocks])
    total: Counter[str] = Counter()
    for path, blocks in loaded.items():
        if path.suffix.lower() != ".pdf":
            continue
        text = "\n".join(basic_clean(b.text) for b in blocks)
        mapping = learn_ligature_map(text, vocab)
        if not mapping:
            continue
        changes = ligature_changes(text, mapping, vocab)
        total[path.name] = sum(changes.values())
        print(f"--- {path.name}: mapowanie {mapping}, zamian: {sum(changes.values())}")
        for (old, new), count in sorted(changes.items()):
            print(f"    {old} → {new}" + (f" ×{count}" if count > 1 else ""))
    print(f"\nRazem zamian: {sum(total.values())} w {len(total)} plikach")
else:
    for path in files:
        for block in load_file(path):
            text = block.text if args.full else block.text[:100].replace("\n", " ")
            print(f"--- {source_ids_for(block.metadata)[0]} ({len(block.text)} znaków)\n{text}")
