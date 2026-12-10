# LinkRAG

Ask questions about any PDF. LinkRAG combines vector RAG with **Open Knowledge Format (OKF)** linked notes, so it finds related pages that plain RAG misses.

> Work in progress: everything works except the evaluation, which is next.

![Compare screen: hybrid finds page 7 that plain RAG missed](docs/compare.png)

## Why

Plain RAG splits a PDF into chunks and returns the ones that look most like the question. It does not know that chunks are connected.

In the sample manual, the question *"The red light is blinking, what should I do?"* needs three pages:

| Page | Says | Plain RAG | LinkRAG hybrid |
|---|---|---|---|
| 5 · Status light | Red blinking means an error code is stored, see Section 6 | found | found (RAG match) |
| 6 · Error codes | E-07 means UV intensity too low, follow Section 7 | ranked 4th | linked from status-light: *cites section 6* |
| 7 · Maintenance | Replace lamp UV-30 and clean the quartz sleeve | **missed** | linked from error-codes: *cites section 7* |

LinkRAG turns the PDF into OKF notes that link to each other, uses RAG to find where to start, then follows the links. Every result says why it was included.

## How it works

1. **Read** the PDF page by page and detect section headings by font size (PyMuPDF).
2. **RAG index:** 120-word overlapping chunks embedded locally with `BAAI/bge-small-en-v1.5` (fastembed), searched with NumPy cosine similarity.
3. **OKF bundle:** one Markdown note per section with YAML frontmatter (`id`, `title`, `pages`, `keywords`, `summary`, `related`). Links come from three rules, with no LLM calls:
   - citations such as "see Section 6" or "page 12"
   - shared codes such as `E-07` or `UV-30`
   - similar meaning (note vectors with cosine of 0.75 or more)
4. **Retrieval modes:**
   - `rag`: top chunks by similarity
   - `okf`: best notes by similarity, then their links
   - `hybrid`: RAG hits choose the seed notes, then links are followed for up to 2 hops. A note's own citations weigh 1.0, shared codes 0.8 and back-references 0.5, with a 0.85 decay per hop.
5. **Answer:** one request to a free OpenRouter model, citing pages like `[p.6]`, then cached.

Example note from the generated bundle:

```yaml
---
id: error-codes
title: 6. Error Codes
pages: [6]
keywords: [CB-20, E-01, E-03, E-05, E-07, E-09, UV-30, ...]
related:
- id: maintenance
  weight: 1.0
  reasons: [error-codes cites section 7, shares CB-20, UV-30]
- id: status-light
  weight: 1.0
  reasons: [status-light cites section 6]
---
```

## 100% free by design

OpenRouter free models allow 50 requests a day (without buying credits) and 20 a minute. So:

- embeddings and the OKF bundle are built locally (0 requests per upload)
- one request per answer, no retry loops; compare mode uses 3
- answers are cached; asking again costs nothing
- with no key, or when the limit is reached, the app shows the retrieved passages with a notice

## Run it

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
copy .env.example .env        # then paste your free OpenRouter key

python scripts\make_sample_pdf.py
python scripts\ask.py samples\aquapure-x200-manual.pdf "The red light is blinking, what should I do?" --mode compare
uvicorn app.main:app --reload # API docs at http://127.0.0.1:8000/docs
python -m pytest -q           # tests never call OpenRouter
```

The first run downloads the embedding model (about 130 MB).

Then, in a second terminal, start the web app:

```powershell
cd frontend
npm install
npm run dev                   # open http://localhost:5173
```

The web app has four screens:

- **Library:** drag and drop a PDF, watch it process, delete it
- **Ask:** chat with a RAG / OKF / Hybrid switch; answers cite pages, and "Why these pages" shows the reason for each one
- **Compare:** one question, three columns, with pages only hybrid found highlighted
- **Graph:** every note and link. Click a note to read it and see why it is linked, or trace a question to see which links hybrid follows (0 AI requests)

![Graph screen: tracing a question from the status light to error codes to maintenance](docs/graph.png)

**Export OKF** downloads the notes as a ZIP of Markdown files.

A meter in the header shows how many of today's 50 free AI answers are used.

### Scripts

| Script | Does |
|---|---|
| `scripts/make_sample_pdf.py` | Creates the 10-page fictional AquaPure X200 manual |
| `scripts/try_rag.py` | Plain RAG search |
| `scripts/build_okf.py` | Builds the OKF bundle and prints every link with its reason |
| `scripts/ask.py` | Ask in `rag`, `okf`, `hybrid` or `compare` mode; `--no-llm` uses 0 requests |

### API

| Method | Path | Does |
|---|---|---|
| POST | `/api/documents` | Upload a PDF (processed in the background) |
| GET | `/api/documents` | List documents and their status |
| GET / DELETE | `/api/documents/{id}` | Status and stats / remove |
| POST | `/api/ask` | `{doc_id, question, mode, use_llm}` returns answer and passages with reasons |
| POST | `/api/compare` | All three modes, plus pages only hybrid found |
| GET | `/api/documents/{id}/graph` | Notes and links for the graph view |
| GET | `/api/documents/{id}/notes/{note_id}` | One note with its Markdown |
| GET | `/api/documents/{id}/okf.zip` | Download the OKF bundle |
| GET | `/api/usage` | Free requests used today |

## Stack

Python, FastAPI, PyMuPDF, fastembed, NumPy, httpx, OpenRouter free models. React 18 + Vite + React Router.

## Limitations

- OKF is a new specification (v0.1, 2026). Real OKF notes are written by people; LinkRAG generates them automatically, so link quality depends on the PDF having headings and cross-references.
- Scanned (image-only) PDFs are not supported (no OCR).

## Roadmap

1. [x] PDF reading and basic RAG
2. [x] OKF bundle builder: notes, frontmatter, auto-links
3. [x] OKF + RAG retrieval and answers via OpenRouter
4. [x] FastAPI endpoints and tests
5. [x] React UI: upload, ask, compare
6. [x] Knowledge graph view and OKF export button
7. [ ] Evaluation and demo
