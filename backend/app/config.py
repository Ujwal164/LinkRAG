"""Central settings. Everything tunable lives here so the rest of the code stays clean."""

import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")

# Where uploaded PDFs and their indexes are stored (one folder per document).
DATA_DIR = BACKEND_DIR / "data"

# Local embedding model (free, runs on CPU, ~130 MB download on first use).
EMBED_MODEL = "BAAI/bge-small-en-v1.5"

# Chunking: size and overlap are measured in words.
CHUNK_WORDS = 120
CHUNK_OVERLAP = 30

# How many chunks RAG returns per question.
TOP_K = 5

# How many notes the okf and hybrid modes return per question.
TOP_NOTES = 4

# OpenRouter (free models only). Set these in backend/.env.
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct:free").strip()
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
DAILY_FREE_REQUESTS = 50
