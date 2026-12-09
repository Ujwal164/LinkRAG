"""Try plain RAG from the terminal.

Run:  python scripts/try_rag.py samples/aquapure-x200-manual.pdf "your question"
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import DATA_DIR  # noqa: E402
from app.pdf_reader import read_pdf  # noqa: E402
from app.rag import RagIndex  # noqa: E402


def main() -> None:
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    pdf, question = Path(sys.argv[1]), sys.argv[2]
    index_dir = DATA_DIR / pdf.stem / "rag"

    if index_dir.exists():
        index = RagIndex.load(index_dir)
    else:
        start = time.perf_counter()
        pages = read_pdf(pdf)
        index = RagIndex.build(pages)
        index.save(index_dir)
        print(f"Indexed {len(pages)} pages into {len(index.chunks)} chunks "
              f"in {time.perf_counter() - start:.1f}s")

    print(f"\nQ: {question}\n")
    for rank, hit in enumerate(index.search(question), 1):
        print(f"#{rank}  page {hit.chunk.page}  score {hit.score:.3f}")
        print(f"    {hit.chunk.text[:160]}...\n")


if __name__ == "__main__":
    main()
