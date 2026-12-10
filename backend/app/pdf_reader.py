"""Step 1a: read a PDF into pages and find section headings.

Headings matter for OKF: each section becomes one knowledge note. They come from:
  1. the PDF's own outline (bookmarks), when it has a usable one
  2. otherwise typography: text clearly bigger than the body, or bold numbered lines
"""

import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import pymupdf

MIN_OUTLINE = 3  # fewer bookmarks than this are not worth trusting
REPEATED_SHARE = 0.3  # a line on this share of pages is a running header or footer
MIN_REPEATS = 4
BOLD = 16  # PyMuPDF font flag

NUMBERED = re.compile(r"^(?:appendix\s+[A-Z]|\d{1,2}(?:\.\d{1,2}){0,3}\.?)\W*\s\W*[A-Z]", re.I)
NUMBER_PREFIX = re.compile(r"^\s*\d{1,3}(?:\.\d{1,3})*\.?\s+")
DOT_LEADERS = re.compile(r"\.{5,}|(?:\. ){5,}")  # "2.1 Scope ........ 4" in a table of contents


@dataclass
class Page:
    number: int  # 1-based, as humans count pages
    text: str
    headings: list[str] = field(default_factory=list)  # lines of `text` that start a section


@dataclass
class _Line:
    text: str
    size: float
    bold: bool


def read_pdf(path: str | Path) -> list[Page]:
    with pymupdf.open(path) as doc:
        raw = [_lines(pdf_page) for pdf_page in doc]
        outline = [(title.strip(), page) for _, title, page in doc.get_toc() if title.strip()]

    furniture = _repeated_lines(raw)
    raw = [[l for l in lines if _shape(l.text) not in furniture and not DOT_LEADERS.search(l.text)]
           for lines in raw]

    pages = _pages_from_outline(raw, outline)
    return pages if pages else _pages_from_typography(raw)


def _lines(pdf_page: pymupdf.Page) -> list[_Line]:
    lines = []
    for block in pdf_page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            spans = [s for s in line["spans"] if s["text"].strip()]
            if spans:
                lines.append(_Line(
                    text=" ".join(s["text"].strip() for s in spans),
                    size=max(s["size"] for s in spans),
                    bold=all(s["flags"] & BOLD for s in spans),
                ))
    return lines


# ---------------------------------------------------------------------- headers and footers
def _repeated_lines(raw: list[list[_Line]]) -> set[str]:
    counts = Counter(shape for lines in raw for shape in {_shape(l.text) for l in lines})
    needed = max(MIN_REPEATS, REPEATED_SHARE * len(raw))
    return {shape for shape, n in counts.items() if n >= needed}


def _shape(text: str) -> str:
    return re.sub(r"\d+", "#", text.lower()).strip()  # "Page 7" and "Page 8" are the same line


# ---------------------------------------------------------------------- headings
def _pages_from_outline(raw: list[list[_Line]], outline: list[tuple[str, int]]) -> list[Page] | None:
    if len(outline) < MIN_OUTLINE:
        return None
    pages = [Page(number=i + 1, text="") for i in range(len(raw))]
    found = 0
    for page, lines in zip(pages, raw):
        texts = [l.text for l in lines]
        cursor = 0
        for title in (t for t, number in outline if number == page.number):
            span = _find_title(texts, title, cursor)
            if span:
                texts[span[0]:span[1]] = [title]  # one clean line, even if it was wrapped
                page.headings.append(title)
                cursor = span[0] + 1
                found += 1
        page.text = "\n".join(texts)
    return pages if found >= len(outline) / 2 else None


def _find_title(texts: list[str], title: str, start: int) -> tuple[int, int] | None:
    """Lines [from, to) that spell `title`. The number may be missing or on its own line."""
    wanted = {_letters(title), _letters(NUMBER_PREFIX.sub("", title))} - {""}
    for i in range(start, len(texts)):
        joined = ""
        for j in range(i, min(i + 4, len(texts))):
            joined += _letters(texts[j])
            if joined in wanted:
                return i, j + 1
            if not any(w.startswith(joined) for w in wanted):
                break
    return None


def _letters(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def _pages_from_typography(raw: list[list[_Line]]) -> list[Page]:
    sizes: Counter[float] = Counter()
    for lines in raw:
        for line in lines:
            sizes[round(line.size, 1)] += len(line.text)
    body = sizes.most_common(1)[0][0] if sizes else 11.0  # the size most characters use

    def is_heading(line: _Line) -> bool:
        if len(line.text) >= 120 or len(_letters(line.text)) < 3:
            return False
        return line.size >= body * 1.2 or (line.bold and bool(NUMBERED.match(line.text)))

    return [Page(number=i + 1, text="\n".join(l.text for l in lines),
                 headings=[l.text for l in lines if is_heading(l)])
            for i, lines in enumerate(raw)]
