"""Step 1d: classic RAG retrieval.

Build: PDF -> pages -> chunks -> vectors, saved to disk.
Search: question -> vector -> cosine similarity with every chunk -> top-k.

We use plain NumPy instead of a vector database: for one PDF (a few thousand
chunks at most) a matrix multiply is instant, and you can see exactly what happens.
"""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .chunker import Chunk, chunk_pages
from .config import TOP_K
from .embedder import embed, embed_query
from .pdf_reader import Page


@dataclass
class Hit:
    chunk: Chunk
    score: float


class RagIndex:
    def __init__(self, chunks: list[Chunk], vectors: np.ndarray):
        self.chunks = chunks
        self.vectors = vectors

    @classmethod
    def build(cls, pages: list[Page]) -> "RagIndex":
        chunks = chunk_pages(pages)
        vectors = embed([c.text for c in chunks])
        return cls(chunks, vectors)

    def search(self, question: str, k: int = TOP_K) -> list[Hit]:
        scores = self.vectors @ embed_query(question)  # cosine similarity per chunk
        best = np.argsort(-scores)[:k]
        return [Hit(self.chunks[i], float(scores[i])) for i in best]

    def save(self, folder: Path) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        np.save(folder / "vectors.npy", self.vectors)
        (folder / "chunks.json").write_text(
            json.dumps([c.to_dict() for c in self.chunks], ensure_ascii=False, indent=1),
            encoding="utf-8",
        )

    @classmethod
    def load(cls, folder: Path) -> "RagIndex":
        chunks = [Chunk(**c) for c in json.loads((folder / "chunks.json").read_text(encoding="utf-8"))]
        return cls(chunks, np.load(folder / "vectors.npy"))
