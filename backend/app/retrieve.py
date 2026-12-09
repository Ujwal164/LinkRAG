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
    if mode == "rag":
        return _rag(doc, question)

    if mode == "okf":
        sims = doc.okf.vectors @ query
        best = np.argsort(-sims)[:2]
        seeds = {doc.okf.notes[i].id: float(sims[i]) for i in best}
        seed_reason = "best matching note"
    else:
        seeds = _seeds_from_rag(doc, question)
        seed_reason = "RAG match"

    scores, why = _spread(doc, seeds, seed_reason)
    note_sims = {n.id: float(s) for n, s in zip(doc.okf.notes, doc.okf.vectors @ query)}
    ranked = sorted(scores, key=lambda nid: (-scores[nid], -note_sims[nid]))[:TOP_NOTES]
    return [_note_passage(doc, nid, scores[nid], why[nid]) for nid in ranked]


# ---------------------------------------------------------------------- rag
def _rag(doc: Document, question: str) -> list[Passage]:
    passages = []
    for hit in doc.rag.search(question, TOP_K):
        note = doc.okf.note_for_page(hit.chunk.page)
        passages.append(Passage(
            pages=[hit.chunk.page], note_id=note.id if note else "",
            title=note.title if note else f"Page {hit.chunk.page}",
            text=hit.chunk.text, score=round(hit.score, 3),
            reason=f"RAG match ({hit.score:.2f})",
        ))
    return passages


def _seeds_from_rag(doc: Document, question: str) -> dict[str, float]:
    best: dict[str, float] = {}
    for hit in doc.rag.search(question, TOP_K):
        note = doc.okf.note_for_page(hit.chunk.page)
        if note:
            best[note.id] = max(best.get(note.id, 0.0), hit.score)
    top = max(best.values())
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


def _note_passage(doc: Document, note_id: str, score: float, reason: str) -> Passage:
    note = doc.okf.by_id[note_id]
    text = note.text if len(note.text) <= MAX_PASSAGE_CHARS else note.text[:MAX_PASSAGE_CHARS] + "..."
    return Passage(pages=note.pages, note_id=note.id, title=note.title, text=text,
                   score=round(score, 3), reason=reason)
