# LinkRAG

Ask questions about any PDF. LinkRAG combines vector RAG with **Open Knowledge Format (OKF)** linked notes, so it finds related pages that plain RAG misses.

> Work in progress. Step 1 (PDF reading and basic RAG retrieval) is done.

## Why

Plain RAG splits a PDF into chunks and returns the ones that look most like the question. It does not know that chunks are connected. In a manual, "red light blinking" (page 5) leads to "error E-07" (page 6), which leads to "replace the UV lamp" (page 7). RAG finds page 5 and misses page 7.

LinkRAG turns the PDF into OKF notes that link to each other, uses RAG to find where to start, then follows the links to collect everything connected.

## Stack

- Backend: Python, FastAPI, PyMuPDF
- Embeddings: fastembed (`BAAI/bge-small-en-v1.5`), runs locally
- Answers: free models on OpenRouter
- Frontend: React

Everything is free to run.

## Run (current step)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

python scripts\make_sample_pdf.py
python scripts\try_rag.py samples\aquapure-x200-manual.pdf "The red light is blinking, what should I do?"
```

The first run downloads the embedding model (about 130 MB).

## Roadmap

1. [x] PDF reading and basic RAG
2. [ ] OKF bundle builder: notes, frontmatter, auto-links
3. [ ] OKF + RAG retrieval and answers via OpenRouter
4. [ ] FastAPI endpoints
5. [ ] React UI: upload, ask, compare
6. [ ] Knowledge graph view and OKF export
7. [ ] Evaluation and demo
