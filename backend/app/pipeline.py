"""Process a PDF once: pages -> RAG index + OKF bundle, saved in its document folder.

Layout of data/<doc_id>/:
    source.pdf     the uploaded file
    rag/           chunks.json, vectors.npy
    okf/           index.md, notes/*.md, note_vectors.npy
"""

from dataclasses import dataclass
from pathlib import Path

from .okf import OkfBundle
from .pdf_reader import read_pdf
from .rag import RagIndex


@dataclass
class Document:
    id: str
    folder: Path
    rag: RagIndex
    okf: OkfBundle


def process(pdf: Path, folder: Path, title: str) -> dict:
    pages = read_pdf(pdf)
    if not any(p.text.strip() for p in pages):
        raise ValueError("No text found. Scanned (image-only) PDFs are not supported.")
    rag = RagIndex.build(pages)
    rag.save(folder / "rag")
    okf = OkfBundle.build(pages)
    okf.save(folder / "okf", title)
    return {
        "pages": len(pages),
        "chunks": len(rag.chunks),
        "notes": len(okf.notes),
        "links": sum(len(n.related) for n in okf.notes) // 2,
    }


def load(doc_id: str, folder: Path) -> Document:
    return Document(doc_id, folder, RagIndex.load(folder / "rag"), OkfBundle.load(folder / "okf"))
