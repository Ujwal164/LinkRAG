"""Step 1a: read a PDF into pages, and find section headings using font size.

Headings matter later for OKF: each section becomes one knowledge note.
"""

from dataclasses import dataclass, field
from pathlib import Path

import pymupdf


@dataclass
class Page:
    number: int  # 1-based, as humans count pages
    text: str
    headings: list[str] = field(default_factory=list)


def read_pdf(path: str | Path) -> list[Page]:
    doc = pymupdf.open(path)
    body_size = _most_common_font_size(doc)
    pages: list[Page] = []

    for index, pdf_page in enumerate(doc):
        headings: list[str] = []
        lines: list[str] = []

        for block in pdf_page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                spans = [s for s in line["spans"] if s["text"].strip()]
                if not spans:
                    continue
                text = " ".join(s["text"].strip() for s in spans)
                lines.append(text)
                # A line clearly bigger than normal body text is treated as a heading.
                if max(s["size"] for s in spans) >= body_size * 1.2 and len(text) < 120:
                    headings.append(text)

        pages.append(Page(number=index + 1, text="\n".join(lines), headings=headings))

    doc.close()
    return pages


def _most_common_font_size(doc: pymupdf.Document) -> float:
    """The font size used by the most characters is the normal body text size."""
    counts: dict[float, int] = {}
    for pdf_page in doc:
        for block in pdf_page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                for span in line["spans"]:
                    size = round(span["size"], 1)
                    counts[size] = counts.get(size, 0) + len(span["text"])
    return max(counts, key=counts.get) if counts else 11.0
