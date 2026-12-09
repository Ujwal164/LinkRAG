"""Build the OKF bundle for a PDF and print every note with its links.

Run:  python scripts/build_okf.py samples/aquapure-x200-manual.pdf
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import DATA_DIR  # noqa: E402
from app.okf import OkfBundle  # noqa: E402
from app.pdf_reader import read_pdf  # noqa: E402


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    pdf = Path(sys.argv[1])
    folder = DATA_DIR / pdf.stem / "okf"

    start = time.perf_counter()
    bundle = OkfBundle.build(read_pdf(pdf))
    bundle.save(folder, pdf.stem)
    links = sum(len(n.related) for n in bundle.notes) // 2
    print(f"{len(bundle.notes)} notes, {links} links in {time.perf_counter() - start:.1f}s -> {folder}\n")

    for note in bundle.notes:
        print(f"{note.id}  (p.{','.join(map(str, note.pages))})  keywords: {', '.join(note.keywords[:5])}")
        for link in note.related:
            print(f"    -> {link['id']:<16} {link['weight']:.2f}  {'; '.join(link['reasons'])}")
        print()


if __name__ == "__main__":
    main()
