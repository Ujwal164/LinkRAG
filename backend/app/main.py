"""Step 4b: the HTTP API.

Run:  uvicorn app.main:app --reload     then open http://127.0.0.1:8000/docs
"""

import io
import os
import time
import zipfile
from typing import Literal

from fastapi import BackgroundTasks, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field

from . import config, store
from .llm import answer, requests_used_today
from .retrieve import MODES, edge, retrieve

app = FastAPI(title="LinkRAG API", version="1.0.0",
              description="Ask questions about PDFs with RAG + Open Knowledge Format links.")

origins = ["http://localhost:5173", "http://127.0.0.1:5173"]
if os.getenv("FRONTEND_ORIGIN"):
    origins.append(os.getenv("FRONTEND_ORIGIN"))
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["*"], allow_headers=["*"])


# ---------------------------------------------------------------------- models
Mode = Literal["rag", "okf", "hybrid"]


class AskRequest(BaseModel):
    doc_id: str
    question: str = Field(min_length=3, max_length=500)
    mode: Mode = "hybrid"
    use_llm: bool = True


class CompareRequest(BaseModel):
    doc_id: str
    question: str = Field(min_length=3, max_length=500)
    use_llm: bool = True


# ---------------------------------------------------------------------- documents
@app.get("/api/health")
def health() -> dict:
    return {"ok": True}


@app.post("/api/documents", status_code=202)
async def upload(background: BackgroundTasks, file: UploadFile = File(...)) -> dict:
    _not_in_demo()
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(400, "Please upload a .pdf file.")
    limit = config.MAX_UPLOAD_MB * 1024 * 1024
    content = await file.read(limit + 1)
    if len(content) > limit:
        raise HTTPException(400, f"PDF is larger than {config.MAX_UPLOAD_MB} MB.")
    if not content.startswith(b"%PDF"):
        raise HTTPException(400, "This file is not a valid PDF.")
    meta = store.create(file.filename, content)
    background.add_task(store.run_processing, meta["id"])
    return meta


@app.get("/api/documents")
def list_documents() -> list[dict]:
    return store.list_all()


@app.get("/api/documents/{doc_id}")
def get_document(doc_id: str) -> dict:
    return _meta_or_404(doc_id)


@app.delete("/api/documents/{doc_id}", status_code=204)
def delete_document(doc_id: str) -> None:
    _not_in_demo()
    try:
        store.delete(doc_id)
    except KeyError:
        raise HTTPException(404, "Document not found.") from None


# ---------------------------------------------------------------------- questions
@app.post("/api/ask")
def ask(req: AskRequest) -> dict:
    doc = _ready_document(req.doc_id)
    return _ask(doc, req.question, req.mode, req.use_llm)


@app.post("/api/compare")
def compare(req: CompareRequest) -> dict:
    doc = _ready_document(req.doc_id)
    results = [_ask(doc, req.question, mode, req.use_llm) for mode in MODES]
    rag_pages = {p for r in results if r["mode"] == "rag" for x in r["passages"] for p in x["pages"]}
    hybrid_pages = {p for r in results if r["mode"] == "hybrid" for x in r["passages"] for p in x["pages"]}
    return {"question": req.question, "results": results,
            "only_in_hybrid": sorted(hybrid_pages - rag_pages)}


def _ask(doc, question: str, mode: str, use_llm: bool) -> dict:
    start = time.perf_counter()
    passages = retrieve(doc, question, mode)
    retrieval_ms = round((time.perf_counter() - start) * 1000)
    result = {"answer": None, "source": "off", "notice": None}
    if use_llm:
        result = answer(doc.folder, question, mode, passages)
    return {"mode": mode, "question": question, "passages": [p.to_dict() for p in passages],
            "retrieval_ms": retrieval_ms, **result}


# ---------------------------------------------------------------------- graph + export
@app.get("/api/documents/{doc_id}/graph")
def graph(doc_id: str) -> dict:
    doc = _ready_document(doc_id)
    nodes = [{"id": n.id, "title": n.title, "pages": n.pages, "keywords": n.keywords,
              "summary": n.summary, "links": len(n.related)} for n in doc.okf.notes]
    edges, seen = [], set()
    for n in doc.okf.notes:
        for link in n.related:
            pair = tuple(sorted((n.id, link["id"])))
            if pair in seen:
                continue
            seen.add(pair)
            reasons = link["reasons"]
            kind = ("reference" if any(" cites " in r for r in reasons)
                    else "shared" if any(r.startswith("shares") for r in reasons) else "similar")
            edges.append({"source": n.id, "target": link["id"], "weight": link["weight"],
                          "kind": kind, "reasons": reasons})
    return {"nodes": nodes, "edges": edges}


@app.get("/api/documents/{doc_id}/notes/{note_id}")
def note(doc_id: str, note_id: str) -> dict:
    doc = _ready_document(doc_id)
    if note_id not in doc.okf.by_id:
        raise HTTPException(404, "Note not found.")
    n = doc.okf.by_id[note_id]
    return {"id": n.id, "title": n.title, "pages": n.pages, "keywords": n.keywords,
            "summary": n.summary, "text": n.text, "markdown": n.to_markdown(),
            "related": [{**link, "follow_weight": edge(n.id, link)[0]} for link in n.related]}


@app.get("/api/documents/{doc_id}/okf.zip")
def export_okf(doc_id: str) -> StreamingResponse:
    meta = _meta_or_404(doc_id)
    if meta["status"] != "ready":
        raise HTTPException(409, "Document is not ready yet.")
    okf_dir = store.folder_of(doc_id) / "okf"
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in [okf_dir / "index.md", *sorted((okf_dir / "notes").glob("*.md"))]:
            zf.write(path, f"{doc_id}-okf/{path.relative_to(okf_dir).as_posix()}")
    buffer.seek(0)
    return StreamingResponse(buffer, media_type="application/zip",
                             headers={"Content-Disposition": f'attachment; filename="{doc_id}-okf.zip"'})


@app.get("/api/usage")
def usage() -> dict:
    return {"used": requests_used_today(), "limit": config.DAILY_FREE_REQUESTS,
            "model": config.OPENROUTER_MODEL, "models": config.OPENROUTER_MODELS,
            "has_key": bool(config.OPENROUTER_API_KEY), "demo": config.DEMO,
            "max_upload_mb": config.MAX_UPLOAD_MB}


# ---------------------------------------------------------------------- helpers
def _not_in_demo() -> None:
    if config.DEMO:
        raise HTTPException(403, "This public demo is read-only. Run LinkRAG yourself to use your own PDFs.")


def _meta_or_404(doc_id: str) -> dict:
    try:
        return store.get(doc_id)
    except KeyError:
        raise HTTPException(404, "Document not found.") from None


def _ready_document(doc_id: str):
    meta = _meta_or_404(doc_id)
    if meta["status"] == "processing":
        raise HTTPException(409, "Document is still processing.")
    if meta["status"] == "failed":
        raise HTTPException(409, f"Document failed to process: {meta['error']}")
    return store.document(doc_id)


# ---------------------------------------------------------------------- web app
# After `npm run build`, this server also serves the React app, so one process is enough to deploy.
WEB = config.BACKEND_DIR.parent / "frontend" / "dist"


@app.get("/{path:path}", include_in_schema=False)
def web_app(path: str) -> FileResponse:
    if path.startswith("api/") or not (WEB / "index.html").exists():
        raise HTTPException(404, "Not found.")
    file = (WEB / path).resolve()
    if path and file.is_relative_to(WEB.resolve()) and file.is_file():
        return FileResponse(file)
    return FileResponse(WEB / "index.html")  # React Router handles /doc/... itself
