"""Process a PDF once: pages -> RAG index + OKF bundle, saved in its document folder.

Layout of data/<doc_id>/:
    source.pdf     the uploaded file
    rag/           chunks.json, vectors.npy
    okf/           index.md, notes/*.md, note_vectors.npy
"""

import re
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from .okf import OkfBundle
from .pdf_reader import read_pdf
from .rag import RagIndex


MIN_OVERLAP = 12  # shared 4-word runs needed before a chunk counts as part of a note


@dataclass
class Document:
    id: str
    folder: Path
    rag: RagIndex
    okf: OkfBundle

    @cached_property
    def notes_of_chunk(self) -> list[list[str]]:
        """For every RAG chunk, the notes its text belongs to, biggest overlap first.

        Several short sections can share a page (and a chunk), so the page number
        alone is not enough to tell which note a chunk came from.
        """
        runs = {n.id: _word_runs(f"{n.title} {n.text}") for n in self.okf.notes}
        owners = []
        for chunk in self.rag.chunks:
            mine = _word_runs(chunk.text)
            overlap = {n.id: len(mine & runs[n.id]) for n in self.okf.notes if chunk.page in n.pages}
            ranked = sorted((nid for nid in overlap if overlap[nid]), key=lambda nid: -overlap[nid])
            owners.append([nid for nid in ranked if overlap[nid] >= MIN_OVERLAP] or ranked[:1])
        return owners

    @cached_property
    def chunks_of_note(self) -> dict[str, list[int]]:
        chunks: dict[str, list[int]] = {n.id: [] for n in self.okf.notes}
        for i, owners in enumerate(self.notes_of_chunk):
            for nid in owners:
                chunks[nid].append(i)
        return chunks


def _word_runs(text: str, size: int = 4) -> set[tuple[str, ...]]:
    words = re.findall(r"\w+", text.lower())
    return {tuple(words[i:i + size]) for i in range(len(words) - size + 1)}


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
