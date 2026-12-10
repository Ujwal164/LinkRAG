"""Step 3a: three ways to find context for a question.

rag     top chunks by vector similarity (plain RAG)
okf     best notes by similarity, then follow their links
hybrid  RAG chunks choose the starting notes, then follow links up to 2 hops

Following links:
  a note's own citation ("see Section 6")  -> weight 1.0  (where the answer continues)
  shares a code like UV-30                 -> weight 0.8
  another note cites this one              -> weight 0.5  (a back-reference)
  similar meaning only                     -> weight 0.6 x similarity
Each hop also multiplies by DECAY, so close notes beat distant ones.
"""

from dataclasses import asdict, dataclass

import numpy as np

from .config import TOP_K, TOP_NOTES
from .embedder import embed_query
from .pipeline import Document

MODES = ("rag", "okf", "hybrid")
DECAY = 0.85
MAX_HOPS = 2
SEED_MARGIN = 0.05  # RAG notes this close to the best one count as full-strength seeds
WEAK_SEED = 0.8  # other RAG notes keep only this share of their score
MAX_PASSAGE_CHARS = 1500


@dataclass
class Passage:
    pages: list[int]
    note_id: str
    title: str
    text: str
    score: float
    reason: str

    def to_dict(self) -> dict:
        return asdict(self)


def retrieve(doc: Document, question: str, mode: str) -> list[Passage]:
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    query = embed_query(question)
    chunk_sims = doc.rag.vectors @ query
    if mode == "rag":
        return _rag(doc, chunk_sims)

    note_sims = {n.id: float(s) for n, s in zip(doc.okf.notes, doc.okf.vectors @ query)}
    if mode == "okf":
        seeds = {nid: note_sims[nid] for nid in sorted(note_sims, key=lambda nid: -note_sims[nid])[:2]}
        seed_reason = "best matching note"
    else:
        seeds = _seeds_from_rag(doc, chunk_sims, note_sims)
        seed_reason = "RAG match"

    scores, why = _spread(doc, seeds, seed_reason)
    ranked = sorted(scores, key=lambda nid: (-scores[nid], -note_sims[nid]))[:TOP_NOTES]
    return [_note_passage(doc, nid, scores[nid], why[nid], chunk_sims) for nid in ranked]


# ---------------------------------------------------------------------- rag
def _rag(doc: Document, chunk_sims: np.ndarray) -> list[Passage]:
    passages = []
    for i in np.argsort(-chunk_sims)[:TOP_K]:
        chunk, owners = doc.rag.chunks[i], doc.notes_of_chunk[i]
        passages.append(Passage(
            pages=[chunk.page], note_id=owners[0] if owners else "",
            title=doc.okf.by_id[owners[0]].title if owners else f"Page {chunk.page}",
            text=chunk.text, score=round(float(chunk_sims[i]), 3),
            reason=f"RAG match ({chunk_sims[i]:.2f})",
        ))
    return passages


def _seeds_from_rag(doc: Document, chunk_sims: np.ndarray, note_sims: dict[str, float]) -> dict[str, float]:
    best: dict[str, float] = {}
    for i in np.argsort(-chunk_sims)[:TOP_K]:
        owners = doc.notes_of_chunk[i]
        if owners:  # a chunk can cover several short sections: take the one closest to the question
            nid = max(owners, key=note_sims.get)
            best[nid] = max(best.get(nid, 0.0), float(chunk_sims[i]))
    top = max(best.values(), default=0.0)
    # Only the clear winners are full seeds; weaker RAG hits are often noise.
    return {nid: s if s >= top - SEED_MARGIN else s * WEAK_SEED for nid, s in best.items()}


# ---------------------------------------------------------------------- graph
def _spread(doc: Document, seeds: dict[str, float], seed_reason: str):
    scores = dict(seeds)
    why = {nid: f"{seed_reason} ({s:.2f})" for nid, s in seeds.items()}
    frontier = dict(seeds)

    for _ in range(MAX_HOPS):
        nxt: dict[str, float] = {}
        for nid, score in frontier.items():
            for link in doc.okf.neighbours(nid):
                weight, label = edge(nid, link)
                candidate = score * weight * DECAY
                if candidate > scores.get(link["id"], 0.0):
                    scores[link["id"]] = candidate
                    why[link["id"]] = f"linked from {nid}: {label}"
                    nxt[link["id"]] = candidate
        frontier = nxt
    return scores, why


def edge(from_id: str, link: dict) -> tuple[float, str]:
    """Weight and readable label for following `link` out of note `from_id`."""
    reasons = link["reasons"]
    own = [r for r in reasons if r.startswith(f"{from_id} cites")]
    if own:
        return 1.0, own[0]
    shared = [r for r in reasons if r.startswith("shares")]
    if shared:
        return 0.8, shared[0]
    back = [r for r in reasons if " cites " in r]
    if back:
        return 0.5, back[0]
    return 0.6 * link["weight"], reasons[0]


def _note_passage(doc: Document, note_id: str, score: float, reason: str, chunk_sims: np.ndarray) -> Passage:
    note = doc.okf.by_id[note_id]
    pages, text = note.pages, note.text
    if len(text) > MAX_PASSAGE_CHARS:
        pages, text = _best_part(doc, note_id, chunk_sims)
    return Passage(pages=pages, note_id=note.id, title=note.title, text=text,
                   score=round(score, 3), reason=reason)


def _best_part(doc: Document, note_id: str, chunk_sims: np.ndarray) -> tuple[list[int], str]:
    """A long note is cut down to its chunks closest to the question, in reading order."""
    chosen: list[int] = []
    size = 0
    for i in sorted(doc.chunks_of_note[note_id], key=lambda i: -chunk_sims[i]):
        length = len(doc.rag.chunks[i].text)
        if chosen and size + length > MAX_PASSAGE_CHARS:
            break
        chosen.append(i)
        size += length
    if not chosen:
        note = doc.okf.by_id[note_id]
        return note.pages[:1], note.text[:MAX_PASSAGE_CHARS] + "..."
    parts = [doc.rag.chunks[i] for i in sorted(chosen)]
    return sorted({c.page for c in parts}), " ... ".join(c.text for c in parts)
