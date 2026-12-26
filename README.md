# LinkRAG

Ask questions about any PDF. LinkRAG combines vector RAG with **Open Knowledge Format (OKF)** linked notes, so it can find related pages that plain RAG misses.

![Compare screen: hybrid finds page 42, with the provider's duties, that plain RAG missed](docs/compare.png)

## Why

Plain RAG splits a PDF into chunks and returns the ones that look most like the question. It does not know that chunks are connected.

Take a real 80-page US standard, [NIST SP 800-63B](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-63b.pdf), and the question *"Are SMS codes sent over the phone network allowed, and what must the provider offer users?"*

| Page | Says | Plain RAG | LinkRAG hybrid |
|---|---|---|---|
| 30 · Section 5.1.3.3 | Codes over the phone network are RESTRICTED, "as described in Section 5.2.10" | found | found (matches the question) |
| 42 · Section 5.2.10 | The provider must offer an alternative, warn users, assess the risk and plan a migration | **missed** | linked from 5.1.3.3: *cites section 5.2.10* |

Page 42 never mentions SMS, so similarity search has no reason to pick it. LinkRAG turns the PDF into OKF notes that link to each other and lets those links raise a note's score. Every result says why it was included.

Does it work in general? It helps, modestly: see [Evaluation](#evaluation).

## How it works

1. **Read** the PDF page by page (PyMuPDF). Section headings come from the PDF's own outline, or from font size and bold numbering when it has none. Running headers and footers are dropped.
2. **RAG index:** 120-word overlapping chunks embedded locally with `BAAI/bge-small-en-v1.5` (fastembed), searched with NumPy cosine similarity.
3. **OKF bundle:** one Markdown note per section with YAML frontmatter (`id`, `title`, `pages`, `keywords`, `summary`, `related`). Links come from three rules, with no LLM calls:
   - citations such as "see Section 5.2.2", "Appendix A" or "page 12"
   - shared codes such as `E-07` or `UV-30`
   - similar meaning (note vectors with cosine of 0.75 or more)
4. **Retrieval modes:**
   - `rag`: the 5 best chunks by similarity
   - `okf`: the 2 best notes by similarity, then their links
   - `hybrid`: every note scores on its own match with the question, plus half the score of the best note linking to it (for up to 2 hops). A note's own citations weigh 1.0, shared codes 0.8 and back-references 0.5. For a long section, the RAG chunks pick the part to send.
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
  reasons: [error-codes cites section 7, "shares CB-20, UV-30"]
- id: status-light
  weight: 1.0
  reasons: [status-light cites section 6]
---
```

## Evaluation

Each question lists exact phrases a full answer needs, and a system scores by how many of them are in the passages it returns. "Linked" questions need text from two or more sections. No AI requests are used, so this measures retrieval, not the written answer.

Hybrid sends more text than plain RAG, which could explain a better score on its own. The fair comparison is therefore plain RAG **given the same number of words**.

**Held-out test: NIST SP 800-207** (59 pages, 18 questions, written and committed before tuning, scored once after it)

| Evidence found | Linked (10) | Direct (8) |
|---|---|---|
| Plain RAG | 45% | 62% |
| Plain RAG, same word budget | 50% | 62% |
| OKF only | **60%** | **75%** |
| LinkRAG hybrid | 55% | **75%** |

**All 46 questions, 3 documents** (two of them were used for tuning)

| Evidence found | Linked (24) | Direct (22) |
|---|---|---|
| Plain RAG | 55% | 77% |
| Plain RAG, same word budget | 61% | 77% |
| OKF only | **73%** | 82% |
| LinkRAG hybrid | 69% | **86%** |

What this says, and what it does not:

- Following links beats plain RAG in both groups, even at the same word budget.
- On the held-out document the lead over same-budget RAG is about one question per group. That is encouraging, not proof.
- Hybrid is not clearly better than OKF alone. It is steadier on direct questions and slightly behind on linked ones.
- All systems still miss a lot on real documents. A small embedding model and 5 passages only go so far.

The evaluation also changed the project. My first version looked great on the small manual I had written for it. On a real NIST PDF it found 4 sections instead of 119, and hybrid did no better than RAG. Fixing that led to outline-based headings, dotted section numbers and the current scoring.

Every question is in [results.md](backend/eval/results.md). To run it yourself: `python eval/run_eval.py` (downloads the two NIST PDFs).

## 100% free by design

OpenRouter free models allow 50 requests a day (without buying credits) and 20 a minute. So:

- embeddings and the OKF bundle are built locally (0 requests per upload)
- one request per answer, no retry loops; compare mode uses 3
- answers are cached; asking again costs nothing
- with no key, or when the limit is reached, the app shows the retrieved passages with a notice

### Which free models

`OPENROUTER_MODEL` in `backend/.env` takes a comma-separated list. All of them go in one request, so when the first is busy or down, OpenRouter tries the next one, with no extra requests used. The default (checked December 2026):

```
OPENROUTER_MODEL=nvidia/nemotron-3.5-super-vl:free,nvidia/nemotron-3.5-lightning:free,google/gemma-4-31b-it:free
```

Free models change often. If answers fail with **429** ("rate-limited upstream": too many people are using that free model) or **404** (the model or its provider is gone), pick current models ending in `:free` at [openrouter.ai/models](https://openrouter.ai/models?max_price=0), put them in the list and restart the backend. Your own daily 50 is shown in the header and is a different limit.

## Run it

You need Python 3.11+ and Node 18+. Get a free key at [openrouter.ai](https://openrouter.ai) → Keys (no card needed).

**First time only**, set up the backend:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
copy .env.example .env        # then paste your key after OPENROUTER_API_KEY=

python scripts\make_sample_pdf.py
python scripts\ask.py samples\aquapure-x200-manual.pdf "The display shows E-07. How do I fix it?" --mode compare
uvicorn app.main:app --reload # API docs at http://127.0.0.1:8000/docs
python -m pytest -q           # tests never call OpenRouter
```

The first run downloads the embedding model (about 130 MB).

**Every time**, use two terminals:

```powershell
# terminal 1: backend
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000

# terminal 2: web app (run npm install once first)
cd frontend
npm run dev                   # open the link it prints, usually http://localhost:5173
```

If PowerShell says running scripts is disabled, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or skip activation and use `.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000`. If Vite says port 5173 is in use, an old dev server is still open; close it or use the port Vite prints. Stop either server with `Ctrl + C`.

The web app has four screens:

- **Library:** drop a PDF on the upload box, watch it process, open it with **Ask** or remove it with the red delete icon. The page fits the screen; only a long document list scrolls.
- **Ask:** chat with a RAG / OKF / Hybrid switch. The question box starts under the hint and moves to the bottom after the first question. Answers cite pages, and "Why these pages" shows the reason for each one.
- **Compare:** one question, three equal-height columns, with pages that hybrid found and RAG missed highlighted
- **Graph:** every note and link. Click a note to read it and see why it is linked, or trace a question to see which links hybrid follows (0 AI requests)

Ask, Compare and Graph share the same header and the same wide question box. On Compare and Graph the box moves to a left sidebar once results arrive; the sidebar can be folded to a thin rail.

The design uses a bone, aubergine and terracotta palette with a light/dark toggle (sun and moon, top right; it remembers your choice and otherwise follows your system). Behind the glass panels a WebGL background of moving grain ribbons runs in four colours; it stops when your system asks for reduced motion. Headings use Roboto Serif and body text Golos Text.

![Graph screen: tracing a question from error codes to maintenance and the parts they share](docs/graph.png)

**Export OKF** downloads the notes as a ZIP of Markdown files.

A meter in the header shows how many of today's 50 free AI answers are used.

### Scripts

| Script | Does |
|---|---|
| `scripts/make_sample_pdf.py` | Creates the 10-page fictional AquaPure X200 manual |
| `scripts/try_rag.py` | Plain RAG search |
| `scripts/build_okf.py` | Builds the OKF bundle and prints every link with its reason |
| `scripts/seed_demo.py` | Adds PDFs to the library from the terminal |
| `eval/run_eval.py` | Compares the modes on 46 questions; `--dev` skips the held-out document |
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

## Deploy

`Dockerfile` builds one container that serves both the API and the web app:

```powershell
docker build -t linkrag .
docker run -p 7860:7860 -e OPENROUTER_API_KEY=your-key linkrag   # open http://localhost:7860
```

The image is a read-only public demo (`LINKRAG_DEMO=1`) with two documents ready: visitors can ask questions but not upload or delete, so strangers never see each other's files. All visitors share the 50 free answers a day; after that they see the retrieved passages.

It used about 280 MB of memory in a test limited to 512 MB, so a small free host is enough.

## Stack

Python 3.11+, FastAPI, PyMuPDF, fastembed, NumPy, httpx, OpenRouter free models. React 18 + Vite + React Router, plain CSS and a small WebGL shader for the background (no UI libraries).

## Limitations

- OKF is a new specification (v0.1, 2026). Real OKF notes are written by people; LinkRAG generates them automatically, so link quality depends on the PDF having headings and cross-references.
- "See page 12" is read as the 12th page of the file, which can differ from the printed page number.
- PDFs can be up to 100 MB (`LINKRAG_MAX_UPLOAD_MB` changes this). Time depends on the amount of text: an 800-page, 89 MB file took about 8 minutes on a laptop CPU.
- Scanned (image-only) PDFs are not supported (no OCR).
- The evaluation is small: 46 questions written by one person.
