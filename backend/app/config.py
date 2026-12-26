"""Central settings. Everything tunable lives here so the rest of the code stays clean."""

import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")

# Where uploaded PDFs and their indexes are stored (one folder per document).
DATA_DIR = Path(os.getenv("LINKRAG_DATA_DIR") or BACKEND_DIR / "data")

# Biggest PDF the app accepts. Time depends on the amount of text, not on megabytes.
MAX_UPLOAD_MB = int(os.getenv("LINKRAG_MAX_UPLOAD_MB") or 100)

# Local embedding model (free, runs on CPU, ~130 MB download on first use).
EMBED_MODEL = "BAAI/bge-small-en-v1.5"

# Chunking: size and overlap are measured in words.
CHUNK_WORDS = 120
CHUNK_OVERLAP = 30

# How many chunks RAG returns per question.
TOP_K = 5

# How many notes the okf and hybrid modes return per question.
TOP_NOTES = 5

# OpenRouter (free models only). Set these in backend/.env.
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()
# One model, or several separated by commas: OpenRouter tries them in order within
# a single request, so a busy free model falls back to the next one.
OPENROUTER_MODELS = [m.strip() for m in os.getenv(
    "OPENROUTER_MODEL",
    "nvidia/nemotron-3.5-super-vl:free,nvidia/nemotron-3.5-lightning:free,google/gemma-4-31b-it:free",
).split(",") if m.strip()]
OPENROUTER_MODEL = OPENROUTER_MODELS[0]
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
DAILY_FREE_REQUESTS = 50

# Public demo: visitors can ask about the documents already there, but not upload or delete.
DEMO = os.getenv("LINKRAG_DEMO", "") == "1"
