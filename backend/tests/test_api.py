"""API tests. They use a temporary data folder and never call OpenRouter.

Run:  python -m pytest -q
"""

import io
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND = Path(__file__).resolve().parent.parent
SAMPLE = BACKEND / "samples" / "aquapure-x200-manual.pdf"
FIX_E07 = "The display shows E-07. How do I fix it?"  # error on page 6, repair on page 7


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    if not SAMPLE.exists():
        subprocess.run([sys.executable, str(BACKEND / "scripts" / "make_sample_pdf.py")], check=True)
    from app import config, llm, main, store

    data = tmp_path_factory.mktemp("data")
    store.DATA_DIR = data
    llm.USAGE_FILE = data / "usage.json"
    config.OPENROUTER_API_KEY = ""  # tests must never spend free requests
    return TestClient(main.app)


@pytest.fixture(scope="module")
def doc_id(client):
    with SAMPLE.open("rb") as f:
        r = client.post("/api/documents", files={"file": ("manual.pdf", f, "application/pdf")})
    assert r.status_code == 202
    return r.json()["id"]


def test_upload_is_processed(client, doc_id):
    meta = client.get(f"/api/documents/{doc_id}").json()
    assert meta["status"] == "ready", meta["error"]
    assert meta["stats"]["pages"] == 10 and meta["stats"]["notes"] == 10
    assert any(d["id"] == doc_id for d in client.get("/api/documents").json())


def test_rejects_non_pdf(client):
    r = client.post("/api/documents", files={"file": ("notes.txt", b"hello", "text/plain")})
    assert r.status_code == 400
    r = client.post("/api/documents", files={"file": ("fake.pdf", b"not a pdf", "application/pdf")})
    assert r.status_code == 400


def test_rejects_too_large_pdf(client, monkeypatch):
    from app import config

    monkeypatch.setattr(config, "MAX_UPLOAD_MB", 0)
    r = client.post("/api/documents", files={"file": ("big.pdf", b"%PDF-1.7 ...", "application/pdf")})
    assert r.status_code == 400 and "larger than 0 MB" in r.json()["detail"]


def test_hybrid_follows_the_chain(client, doc_id):
    r = client.post("/api/ask", json={"doc_id": doc_id, "question": FIX_E07, "mode": "hybrid", "use_llm": False})
    pages = [p["pages"][0] for p in r.json()["passages"]]
    assert {6, 7} <= set(pages)
    reasons = {p["pages"][0]: p["reason"] for p in r.json()["passages"]}
    assert "linked from error-codes" in reasons[7]


def test_rag_misses_page_7(client, doc_id):
    r = client.post("/api/ask", json={"doc_id": doc_id, "question": FIX_E07, "mode": "rag", "use_llm": False})
    assert 7 not in [p["pages"][0] for p in r.json()["passages"]]


def test_compare_highlights_hybrid_only_pages(client, doc_id):
    r = client.post("/api/compare", json={"doc_id": doc_id, "question": FIX_E07, "use_llm": False})
    body = r.json()
    assert [x["mode"] for x in body["results"]] == ["rag", "okf", "hybrid"]
    assert 7 in body["only_in_hybrid"]


def test_answer_falls_back_without_key(client, doc_id):
    r = client.post("/api/ask", json={"doc_id": doc_id, "question": FIX_E07})
    body = r.json()
    assert body["source"] == "fallback" and "OPENROUTER_API_KEY" in body["notice"]
    assert client.get("/api/usage").json()["used"] == 0


def test_graph_and_note(client, doc_id):
    g = client.get(f"/api/documents/{doc_id}/graph").json()
    assert len(g["nodes"]) == 10
    pairs = {tuple(sorted((e["source"], e["target"]))) for e in g["edges"]}
    assert ("error-codes", "status-light") in pairs and ("error-codes", "maintenance") in pairs
    n = client.get(f"/api/documents/{doc_id}/notes/error-codes").json()
    assert n["markdown"].startswith("---\nid: error-codes")


def test_export_zip(client, doc_id):
    r = client.get(f"/api/documents/{doc_id}/okf.zip")
    names = zipfile.ZipFile(io.BytesIO(r.content)).namelist()
    assert any(n.endswith("index.md") for n in names)
    assert sum(n.endswith(".md") and "/notes/" in n for n in names) == 10


def test_unknown_and_unsafe_ids(client):
    assert client.get("/api/documents/nope-123").status_code == 404
    assert client.get("/api/documents/..%2F..%2Fsecrets").status_code == 404
    r = client.post("/api/ask", json={"doc_id": "nope", "question": "hello there"})
    assert r.status_code == 404


def test_delete(client):
    with SAMPLE.open("rb") as f:
        new_id = client.post("/api/documents", files={"file": ("tmp.pdf", f, "application/pdf")}).json()["id"]
    assert client.delete(f"/api/documents/{new_id}").status_code == 204
    assert client.get(f"/api/documents/{new_id}").status_code == 404


def test_demo_mode_is_read_only(client, doc_id, monkeypatch):
    from app import config

    monkeypatch.setattr(config, "DEMO", True)
    with SAMPLE.open("rb") as f:
        assert client.post("/api/documents", files={"file": ("x.pdf", f, "application/pdf")}).status_code == 403
    assert client.delete(f"/api/documents/{doc_id}").status_code == 403
    assert client.get("/api/usage").json()["demo"] is True
    assert client.get(f"/api/documents/{doc_id}").status_code == 200


def test_web_app_never_serves_files_outside_dist(client):
    for path in ("/..%2F..%2Fbackend%2F.env", "/%2e%2e/%2e%2e/backend/.env", "/api/nope"):
        r = client.get(path)
        assert r.status_code == 404 or "<div id=\"root\">" in r.text
