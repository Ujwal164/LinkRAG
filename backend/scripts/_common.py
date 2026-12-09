"""Shared helper for scripts: process a PDF once, then load it."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import DATA_DIR  # noqa: E402
from app.pipeline import Document, load, process  # noqa: E402


def document_for(pdf: str | Path) -> Document:
    pdf = Path(pdf)
    folder = DATA_DIR / pdf.stem
    if not (folder / "okf" / "index.md").exists() or not (folder / "rag" / "chunks.json").exists():
        print(f"Processing {pdf.name} ...")
        stats = process(pdf, folder, pdf.stem)
        print(f"  {stats}")
    return load(pdf.stem, folder)
