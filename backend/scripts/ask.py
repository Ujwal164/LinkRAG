"""Ask a question from the terminal in one mode, or compare all three.

Run:
  python scripts/ask.py samples/aquapure-x200-manual.pdf "The red light is blinking, what should I do?"
  python scripts/ask.py samples/aquapure-x200-manual.pdf "..." --mode compare     (uses up to 3 requests)
  python scripts/ask.py samples/aquapure-x200-manual.pdf "..." --mode rag --no-llm (0 requests)
"""

import argparse
import time

from _common import document_for

from app.llm import answer, requests_used_today
from app.retrieve import MODES, retrieve


def run(doc, question: str, mode: str, use_llm: bool) -> None:
    start = time.perf_counter()
    passages = retrieve(doc, question, mode)
    found = time.perf_counter() - start
    print(f"\n=== {mode.upper()} | pages {[p.pages[0] for p in passages]} | retrieval {found * 1000:.0f} ms")
    for p in passages:
        print(f"  p.{','.join(map(str, p.pages)):<4} {p.score:.3f}  {p.reason}")

    if not use_llm:
        return
    result = answer(doc.folder, question, mode, passages)
    if result["answer"]:
        model = f" | {result['model']}" if result.get("model") else ""
        print(f"\n[{result['source']}{model}] {result['answer']}")
    else:
        print(f"\n[notice] {result['notice']}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("pdf")
    parser.add_argument("question")
    parser.add_argument("--mode", default="hybrid", choices=[*MODES, "compare"])
    parser.add_argument("--no-llm", action="store_true", help="retrieval only, uses 0 requests")
    args = parser.parse_args()

    doc = document_for(args.pdf)
    print(f"Q: {args.question}")
    for mode in (MODES if args.mode == "compare" else [args.mode]):
        run(doc, args.question, mode, not args.no_llm)
    print(f"\nFree requests used today: {requests_used_today()}/50")


if __name__ == "__main__":
    main()
