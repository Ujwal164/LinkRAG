"""Step 1b: split pages into small overlapping chunks.

Why overlap? If an important sentence sits on a chunk boundary, overlap makes sure
it appears whole in at least one chunk.
"""

from dataclasses import asdict, dataclass

from .config import CHUNK_OVERLAP, CHUNK_WORDS
from .pdf_reader import Page


@dataclass
class Chunk:
    id: int
    page: int
    text: str

    def to_dict(self) -> dict:
        return asdict(self)


def chunk_pages(pages: list[Page], size: int = CHUNK_WORDS, overlap: int = CHUNK_OVERLAP) -> list[Chunk]:
    chunks: list[Chunk] = []
    step = size - overlap

    for page in pages:
        words = page.text.split()
        for start in range(0, max(len(words), 1), step):
            piece = words[start : start + size]
            if not piece:
                break
            chunks.append(Chunk(id=len(chunks), page=page.number, text=" ".join(piece)))
            if start + size >= len(words):
                break

    return chunks
