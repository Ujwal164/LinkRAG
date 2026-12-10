"""Step 2: build an Open Knowledge Format (OKF) bundle from a PDF.

An OKF bundle is a folder of Markdown notes. Each note starts with YAML
frontmatter (id, title, pages, keywords, summary, related) followed by its text.
The `related` links are what plain RAG is missing: they connect pages that
belong together even when they use different words.

Links are found three ways, with no LLM calls:
  A. references   "see Section 6", "page 12"          weight 1.0
  B. shared codes  E-07, UV-30, CB-20 in both notes    weight 0.8
  C. meaning       note vectors with high cosine        weight = similarity
"""

import math
import re
from collections import Counter
from dataclasses import dataclass, field
from itertools import combinations
from pathlib import Path

import numpy as np
import yaml

from .embedder import embed
from .pdf_reader import Page

# "see Section 5.2.2", "Sections 4.1 and 4.2", "page 12", "Appendix A".
# Skips "Section 3 of SP 800-53", which points to another document.
_NUM = r"\d{1,3}(?:\.\d{1,3})*"
REF = re.compile(
    rf"\b(?:(?:page|p\.)\s*(?P<page>\d{{1,3}})\b"
    rf"|(?:sections?|sec\.)\s*(?P<sections>(?>{_NUM}(?:(?:\s*,\s*(?:and\s+|or\s+)?|\s+and\s+|\s+or\s+){_NUM})*))"
    rf"|appendix\s+(?P<appendix>(?-i:[A-Z]))\b)"
    r"(?!\s+of\s+(?!this|the))", re.I)
NUMBER = re.compile(_NUM)
ENTITY = re.compile(r"\b[A-Z]{1,3}-\d{1,3}\b")
SECTION_NUMBER = re.compile(r"^\s*(?:appendix\s+([A-Z])\b\W*|(\d{1,3}(?:\.\d{1,3})*)[.)]?\s)", re.I)
WORD = re.compile(r"[a-z][a-z-]{2,}")

SIMILARITY_MIN = 0.75  # rule C threshold
SIMILARITY_MAX_LINKS = 3  # rule C: at most this many meaning-links per note
COMMON_CODE_SHARE = 0.25  # rule B: a code in more notes than this connects nothing in particular

STOPWORDS = set("""
the and for are but not you your with this that from have has was were will can
into than then them they their there these those when what which while where who
its also any all each every other some such only same more most very after before
about above below over under again further once here both few own just should
would could does did doing done being been our out off per use used using may
must one two three four five six seven eight nine ten section page see read
always away first goes itself means part described explained like make makes too
""".split())


@dataclass
class Note:
    id: str
    title: str
    pages: list[int]
    text: str
    number: str | None = None  # "6. Error Codes" -> "6", used to resolve "see Section 6"
    summary: str = ""
    keywords: list[str] = field(default_factory=list)
    related: list[dict] = field(default_factory=list)  # [{id, weight, reasons}]

    def to_markdown(self) -> str:
        meta = {
            "id": self.id,
            "title": self.title,
            "pages": self.pages,
            "keywords": self.keywords,
            "summary": self.summary,
            "related": self.related,
        }
        if self.number is not None:
            meta["section"] = self.number
        front = yaml.safe_dump(meta, sort_keys=False, allow_unicode=True, width=1000)
        return f"---\n{front}---\n\n# {self.title}\n\n{self.text}\n"

    @classmethod
    def from_markdown(cls, source: str) -> "Note":
        _, front, body = source.split("---\n", 2)
        meta = yaml.safe_load(front)
        text = body.strip()
        heading = f"# {meta['title']}"
        if text.startswith(heading):
            text = text[len(heading):].strip()
        return cls(
            id=meta["id"], title=meta["title"], pages=meta["pages"], text=text,
            number=meta.get("section"), summary=meta.get("summary", ""),
            keywords=meta.get("keywords", []), related=meta.get("related", []),
        )


class OkfBundle:
    def __init__(self, notes: list[Note], vectors: np.ndarray):
        self.notes = notes
        self.vectors = vectors  # one vector per note, same order
        self.by_id = {n.id: n for n in notes}

    # ------------------------------------------------------------------ build
    @classmethod
    def build(cls, pages: list[Page]) -> "OkfBundle":
        notes = _split_sections(pages)
        _add_summaries(notes)
        _add_keywords(notes)
        vectors = embed([f"{n.title}\n{n.text}" for n in notes])
        _link(notes, vectors)
        return cls(notes, vectors)

    def neighbours(self, note_id: str) -> list[dict]:
        return self.by_id[note_id].related

    # ------------------------------------------------------------------ disk
    def save(self, folder: Path, doc_title: str) -> None:
        notes_dir = folder / "notes"
        notes_dir.mkdir(parents=True, exist_ok=True)
        for old in notes_dir.glob("*.md"):
            old.unlink()
        for note in self.notes:
            (notes_dir / f"{note.id}.md").write_text(note.to_markdown(), encoding="utf-8")
        (folder / "index.md").write_text(self._index(doc_title), encoding="utf-8")
        np.save(folder / "note_vectors.npy", self.vectors)

    @classmethod
    def load(cls, folder: Path) -> "OkfBundle":
        order = [line.split("](notes/")[1].split(".md)")[0]
                 for line in (folder / "index.md").read_text(encoding="utf-8").splitlines()
                 if "](notes/" in line]
        notes = [Note.from_markdown((folder / "notes" / f"{i}.md").read_text(encoding="utf-8"))
                 for i in order]
        return cls(notes, np.load(folder / "note_vectors.npy"))

    def _index(self, doc_title: str) -> str:
        lines = [
            "---",
            yaml.safe_dump({"title": doc_title, "format": "OKF", "notes": len(self.notes)},
                           sort_keys=False).strip(),
            "---",
            "",
            f"# {doc_title}",
            "",
            "Knowledge notes generated by LinkRAG. Each note links to related notes in its frontmatter.",
            "",
        ]
        for n in self.notes:
            pages = ", ".join(map(str, n.pages))
            lines.append(f"- [{n.title}](notes/{n.id}.md) · p. {pages} · {len(n.related)} links")
        return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------- sections
def _split_sections(pages: list[Page]) -> list[Note]:
    """Every heading starts a new note. No headings at all -> one note per page."""
    has_headings = any(p.headings for p in pages)
    notes: list[Note] = []
    current: Note | None = None

    for page in pages:
        lines = page.text.splitlines()
        if not has_headings:
            notes.append(Note(id="", title=f"Page {page.number}", pages=[page.number],
                              text=_clean(page.text)))
            continue
        for line in lines:
            if line in page.headings:
                current = Note(id="", title=line.strip(), pages=[page.number], text="")
                notes.append(current)
                continue
            if current is None:  # text before the first heading
                current = Note(id="", title="Front matter", pages=[page.number], text="")
                notes.append(current)
            if page.number not in current.pages:
                current.pages.append(page.number)
            current.text += line + "\n"

    notes = [n for n in notes if n.text.strip()]
    used: set[str] = set()
    for n in notes:
        n.text = _clean(n.text)
        match = SECTION_NUMBER.match(n.title)
        n.number = (match.group(1) or match.group(2)).upper() if match else None
        n.id = _unique(_slug(n.title), used)
    return notes


def _clean(text: str) -> str:
    # Drop page-number footers like "Page 7" and join lines into paragraphs.
    lines = [l for l in text.splitlines() if not re.fullmatch(r"\s*(page\s*)?\d{1,4}\s*", l, re.I)]
    return re.sub(r"\s+", " ", " ".join(lines)).strip()


def _slug(title: str) -> str:
    words = SECTION_NUMBER.sub("", title) or title
    slug = re.sub(r"[^a-z0-9]+", "-", words.lower()).strip("-")
    return slug[:50] or "note"


def _unique(slug: str, used: set[str]) -> str:
    candidate, i = slug, 2
    while candidate in used:
        candidate, i = f"{slug}-{i}", i + 1
    used.add(candidate)
    return candidate


# ---------------------------------------------------------------------- summary + keywords
def _add_summaries(notes: list[Note]) -> None:
    for n in notes:
        sentences = re.split(r"(?<=[.!?])\s+", n.text)
        summary = " ".join(sentences[:2])
        n.summary = summary if len(summary) <= 220 else summary[:217].rsplit(" ", 1)[0] + "..."


def _add_keywords(notes: list[Note], top: int = 6) -> None:
    """TF-IDF: words frequent in this note but rare in the others score highest."""
    docs = [Counter(w for w in WORD.findall(n.text.lower()) if w not in STOPWORDS) for n in notes]
    df = Counter(w for d in docs for w in d)
    total = len(notes)
    for n, counts in zip(notes, docs):
        scores = {w: c * math.log((1 + total) / (1 + df[w])) for w, c in counts.items()}
        words = sorted(scores, key=lambda w: (-scores[w], w))[:top]
        codes = sorted(set(ENTITY.findall(n.text)))
        n.keywords = codes + [w for w in words if w.upper() not in codes]


# ---------------------------------------------------------------------- links
def _link(notes: list[Note], vectors: np.ndarray) -> None:
    links: dict[tuple[str, str], dict] = {}

    def add(a: Note, b: Note, weight: float, reason: str) -> None:
        if a.id == b.id:
            return
        key = tuple(sorted((a.id, b.id)))  # links are two-way
        entry = links.setdefault(key, {"weight": 0.0, "reasons": []})
        entry["weight"] = max(entry["weight"], round(weight, 3))
        if reason not in entry["reasons"]:
            entry["reasons"].append(reason)

    by_number = {n.number: n for n in notes if n.number is not None}

    # A. explicit references
    for a in notes:
        for ref in REF.finditer(a.text):
            if ref["page"]:
                target = next((n for n in notes if int(ref["page"]) in n.pages), None)
                cited = [(target, f"page {ref['page']}")]
            elif ref["appendix"]:
                cited = [(by_number.get(ref["appendix"]), f"appendix {ref['appendix']}")]
            else:
                cited = [(_section(by_number, num), f"section {num}") for num in NUMBER.findall(ref["sections"])]
            for target, label in cited:
                if target:
                    add(a, target, 1.0, f"{a.id} cites {label}")

    # B. shared codes (part numbers, error codes)
    codes = {n.id: set(ENTITY.findall(n.text)) for n in notes}
    spread = Counter(code for found in codes.values() for code in found)
    common = {code for code, n in spread.items() if n > max(4, COMMON_CODE_SHARE * len(notes))}
    for a, b in combinations(notes, 2):
        shared = (codes[a.id] & codes[b.id]) - common
        if shared:
            add(a, b, 0.8, "shares " + ", ".join(sorted(shared)))

    # C. similar meaning
    sims = vectors @ vectors.T
    for i, a in enumerate(notes):
        order = [j for j in np.argsort(-sims[i]) if j != i][:SIMILARITY_MAX_LINKS]
        for j in order:
            if sims[i, j] >= SIMILARITY_MIN:
                add(a, notes[j], float(sims[i, j]), f"similar meaning ({sims[i, j]:.2f})")

    for n in notes:
        related = []
        for (x, y), entry in links.items():
            if n.id in (x, y):
                related.append({"id": y if n.id == x else x, **entry})
        n.related = sorted(related, key=lambda r: (-r["weight"], r["id"]))


def _section(by_number: dict[str, Note], number: str) -> Note | None:
    """Section 5.1.1.2 if it is a note, otherwise its closest parent: 5.1.1, then 5.1, then 5."""
    while number:
        if number in by_number:
            return by_number[number]
        number = number.rpartition(".")[0]
    return None
