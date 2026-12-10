"""Put sample PDFs in the library, ready to ask about. Skips any that are already there.

Run:  python scripts/make_sample_pdf.py
      python scripts/seed_demo.py samples/aquapure-x200-manual.pdf [more.pdf ...]
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import store  # noqa: E402


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    existing = {d["filename"] for d in store.list_all()}
    for pdf in map(Path, sys.argv[1:]):
        if pdf.name in existing:
            print(f"{pdf.name}: already in the library")
            continue
        doc_id = store.create(pdf.name, pdf.read_bytes())["id"]
        store.run_processing(doc_id)
        meta = store.get(doc_id)
        if meta["status"] != "ready":
            sys.exit(f"{pdf.name} failed: {meta['error']}")
        print(f"{pdf.name}: {meta['stats']}")


if __name__ == "__main__":
    main()
