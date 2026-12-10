"""Step 3a: three ways to find context for a question.

rag     top chunks by vector similarity (plain RAG)
okf     the two best notes by similarity, then follow their links
hybrid  every note scores on its own match with the question, plus a boost
        from the notes that link to it. RAG chunks then pick the right part
        of notes that are too long to send whole.

Following links:
  a note's own citation ("see Section 6")  -> weight 1.0  (where the answer continues)
  shares a code like UV-30                 -> weight 0.8
  another note cites this one              -> weight 0.5  (a back-reference)
  similar meaning only                     -> weight 0.6 x similarity
"""

from dataclasses import asdict, dataclass

import numpy as np

from .config import TOP_K, TOP_NOTES
from .embedder import embed_query
from .pipeline import Document

MODES = ("rag", "okf", "hybrid")
MAX_HOPS = 2
DECAY = 0.85  # okf: each hop keeps this share of the score
LINK_BOOST = 0.5  # hybrid: how much of a linking note's score is passed on (0.4 to 0.6 scored alike)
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
        scores, why = _follow_from_best(doc, note_sims)
    else:
        scores, why = _match_plus_links(doc, note_sims)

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


# ---------------------------------------------------------------------- okf
def _follow_from_best(doc: Document, note_sims: dict[str, float]) -> tuple[dict[str, float], dict[str, str]]:
    best = sorted(note_sims, key=lambda nid: -note_sims[nid])[:2]
    scores = {nid: note_sims[nid] for nid in best}
    why = {nid: f"best matching note ({note_sims[nid]:.2f})" for nid in best}
    frontier = dict(scores)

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


# ---------------------------------------------------------------------- hybrid
def _match_plus_links(doc: Document, note_sims: dict[str, float]) -> tuple[dict[str, float], dict[str, str]]:
    own = _stretch(note_sims)
    why = {nid: f"matches the question ({note_sims[nid]:.2f})" for nid in own}
    scores = dict(own)

    for _ in range(MAX_HOPS):
        boosts: dict[str, tuple[float, str]] = {}
        for nid, score in scores.items():
            for link in doc.okf.neighbours(nid):
                weight, label = edge(nid, link)
                boost = LINK_BOOST * weight * score
                if boost > boosts.get(link["id"], (0.0, ""))[0]:
                    boosts[link["id"]] = (boost, f"linked from {nid}: {label}")
        scores = {nid: own[nid] + boosts.get(nid, (0.0, ""))[0] for nid in own}
        for nid, (boost, reason) in boosts.items():
            if boost > own[nid]:  # the link did more than the note's own match
                why[nid] = reason
    return scores, why


def _stretch(sims: dict[str, float]) -> dict[str, float]:
    """Similarities sit close together (0.72, 0.75, 0.78), which hides the real differences.
    Spread them out: an average note becomes 0 and the best one becomes 1."""
    low = sum(sims.values()) / len(sims)
    span = max(sims.values()) - low
    if span <= 0:
        return dict.fromkeys(sims, 1.0)
    return {nid: max(0.0, (s - low) / span) for nid, s in sims.items()}


# ---------------------------------------------------------------------- links
def edge(from_id: str, link: dict) -> tuple[float, str]:
    """Weight and readable label for following `link` out of note `from_id`."""
    reasons = link["reasons"]
    own = [r for r in reasons if r.startswith(f"{from_id} cites")]
    if own:
        return 1.0, own[0].removeprefix(f"{from_id} ")  # "cites section 7"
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
