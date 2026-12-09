"""Step 4a: documents on disk, one folder per document under data/.

data/<doc_id>/status.json holds id, title, status (processing | ready | failed),
error and stats. Loaded documents are kept in memory so questions are fast.
"""

import json
import re
import shutil
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from .config import DATA_DIR
from .pipeline import Document, load, process

_loaded: dict[str, Document] = {}
_lock = threading.Lock()
ID_PATTERN = re.compile(r"^[a-z0-9-]{1,80}$")


def folder_of(doc_id: str) -> Path:
    if not ID_PATTERN.match(doc_id):  # never let an id escape the data folder
        raise KeyError(doc_id)
    return DATA_DIR / doc_id


def create(filename: str, content: bytes) -> dict:
    stem = re.sub(r"[^a-z0-9]+", "-", Path(filename).stem.lower()).strip("-")[:40] or "document"
    doc_id = f"{stem}-{uuid.uuid4().hex[:6]}"
    folder = folder_of(doc_id)
    folder.mkdir(parents=True)
    (folder / "source.pdf").write_bytes(content)
    meta = {
        "id": doc_id,
        "title": Path(filename).stem,
        "filename": filename,
        "status": "processing",
        "error": None,
        "stats": None,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    _write_meta(doc_id, meta)
    return meta


def run_processing(doc_id: str) -> None:
    """Runs in the background after upload."""
    meta = get(doc_id)
    folder = folder_of(doc_id)
    try:
        meta["stats"] = process(folder / "source.pdf", folder, meta["title"])
        meta["status"] = "ready"
    except Exception as error:  # report any failure to the UI instead of crashing the worker
        meta["status"], meta["error"] = "failed", str(error) or type(error).__name__
    _write_meta(doc_id, meta)


def get(doc_id: str) -> dict:
    path = folder_of(doc_id) / "status.json"
    if not path.exists():
        raise KeyError(doc_id)
    return json.loads(path.read_text(encoding="utf-8"))


def list_all() -> list[dict]:
    docs = []
    for path in DATA_DIR.glob("*/status.json"):
        docs.append(json.loads(path.read_text(encoding="utf-8")))
    return sorted(docs, key=lambda d: d["created_at"], reverse=True)


def document(doc_id: str) -> Document:
    with _lock:
        if doc_id not in _loaded:
            _loaded[doc_id] = load(doc_id, folder_of(doc_id))
        return _loaded[doc_id]


def delete(doc_id: str) -> None:
    folder = folder_of(doc_id)
    if not folder.exists():
        raise KeyError(doc_id)
    with _lock:
        _loaded.pop(doc_id, None)
    shutil.rmtree(folder)


def _write_meta(doc_id: str, meta: dict) -> None:
    (folder_of(doc_id) / "status.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
