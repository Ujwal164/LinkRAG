"""Step 7: does following links really find more of the answer than plain RAG?

Each question lists evidence: exact phrases from the PDF that a full answer needs.
A mode scores by how much of that evidence is inside the passages it returns.
  direct  the answer is in one place
  linked  the answer is spread over two or more sections

Hybrid returns more text than plain RAG, which alone could explain a better score.
So "rag+" is plain RAG given at least as many words as hybrid used on the same question.

The "dev" documents were used while tuning retrieval, so only the "test" document, whose
questions were committed before any tuning, says how well this works on something new.

Uses 0 AI requests.
Run:  python eval/run_eval.py          all documents, writes eval/results.md
      python eval/run_eval.py --dev    dev documents only, for tuning
"""

import json
import re
import sys
import tempfile
from pathlib import Path

import httpx
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from app.embedder import embed_query  # noqa: E402
from app.pdf_reader import read_pdf  # noqa: E402
from app.pipeline import Document, load, process  # noqa: E402
from app.retrieve import retrieve  # noqa: E402

SAMPLES = HERE.parent / "samples"
SYSTEMS = ("rag", "rag+", "okf", "hybrid")
LABELS = {"rag": "Plain RAG", "rag+": "Plain RAG, same word budget as hybrid", "okf": "OKF only",
          "hybrid": "**LinkRAG hybrid**"}


def main() -> None:
    dev_only = "--dev" in sys.argv
    rows = []
    for doc_spec in json.loads((HERE / "questions.json").read_text(encoding="utf-8")):
        if dev_only and doc_spec["split"] != "dev":
            continue
        pdf = _fetch(doc_spec)
        _check_evidence(pdf, doc_spec)
        with tempfile.TemporaryDirectory() as tmp:
            stats = process(pdf, Path(tmp), doc_spec["name"])
            print(f"{doc_spec['name']}: {stats}")
            doc = load("eval", Path(tmp))
            for item in doc_spec["questions"]:
                rows += _score(doc, f"{doc_spec['name']} ({doc_spec['split']})", item)

    report = _report(rows)
    if not dev_only:
        (HERE / "results.md").write_text(report, encoding="utf-8")
    print("\n" + report)


# ---------------------------------------------------------------------- scoring
def _score(doc: Document, doc_name: str, item: dict) -> list[dict]:
    texts = {mode: [p.text for p in retrieve(doc, item["q"], mode)] for mode in ("rag", "okf", "hybrid")}
    texts["rag+"] = _rag_with_budget(doc, item["q"], _words(texts["hybrid"]))
    rows = []
    for system in SYSTEMS:
        found = [any(_plain(e) in _plain(t) for t in texts[system]) for e in item["evidence"]]
        rows.append({"doc": doc_name, "type": item["type"], "q": item["q"], "system": system,
                     "recall": sum(found) / len(found), "words": _words(texts[system])})
    return rows


def _rag_with_budget(doc: Document, question: str, budget: int) -> list[str]:
    texts: list[str] = []
    for i in np.argsort(-(doc.rag.vectors @ embed_query(question))):
        if _words(texts) >= budget:
            break
        texts.append(doc.rag.chunks[i].text)
    return texts


def _words(texts: list[str]) -> int:
    return sum(len(t.split()) for t in texts)


def _plain(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


# ---------------------------------------------------------------------- report
def _report(rows: list[dict]) -> str:
    out = ["# Evaluation results", "", "Made by `python eval/run_eval.py`. No AI requests are used.", "",
           "- **Evidence found**: average share of the needed phrases that are in the returned passages",
           "- **Complete**: questions where every needed phrase was returned", ""]
    for doc in dict.fromkeys(r["doc"] for r in rows):
        out += [f"## {doc}", ""]
        for kind in ("linked", "direct"):
            group = [r for r in rows if r["doc"] == doc and r["type"] == kind]
            n = len({r["q"] for r in group})
            out += [f"**{kind.capitalize()} questions ({n})**", "",
                    "| System | Evidence found | Complete | Words sent |", "|---|---|---|---|"]
            for system in SYSTEMS:
                mine = [r for r in group if r["system"] == system]
                out.append(f"| {LABELS[system]} | {np.mean([r['recall'] for r in mine]):.0%} "
                           f"| {sum(r['recall'] == 1 for r in mine)} / {n} | {np.mean([r['words'] for r in mine]):.0f} |")
            out.append("")
    out += ["## Every question", "", "| Document | Type | Question | RAG | RAG same budget | OKF | Hybrid |",
            "|---|---|---|---|---|---|---|"]
    for doc, q in dict.fromkeys((r["doc"], r["q"]) for r in rows):
        mine = {r["system"]: r for r in rows if (r["doc"], r["q"]) == (doc, q)}
        cells = " | ".join(f"{mine[s]['recall']:.0%}" for s in SYSTEMS)
        out.append(f"| {doc} | {mine['rag']['type']} | {q} | {cells} |")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------------- documents
def _fetch(doc_spec: dict) -> Path:
    pdf = SAMPLES / doc_spec["file"]
    if not pdf.exists():
        if "url" not in doc_spec:
            sys.exit(f"{pdf} is missing. Run: python scripts/make_sample_pdf.py")
        print(f"Downloading {doc_spec['url']}")
        response = httpx.get(doc_spec["url"], follow_redirects=True, timeout=120).raise_for_status()
        pdf.write_bytes(response.content)
    return pdf


def _check_evidence(pdf: Path, doc_spec: dict) -> None:
    """A typo in the evidence would count as a miss for every system, so fail loudly instead."""
    text = _plain(" ".join(p.text for p in read_pdf(pdf)))
    missing = [e for item in doc_spec["questions"] for e in item["evidence"] if _plain(e) not in text]
    if missing:
        sys.exit(f"Evidence not found in {pdf.name}: {missing}")


if __name__ == "__main__":
    main()
