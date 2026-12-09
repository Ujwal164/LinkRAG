"""Step 3b: write the answer with a free OpenRouter model.

Budget rules (free tier = 50 requests a day):
  * exactly one request per answer, no retry loops
  * answers are cached per document, so repeated questions cost nothing
  * on any failure (no key, 401, 404, 429, network) we return the passages
    with a notice instead of an error
"""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import httpx

from . import config
from .retrieve import Passage

SYSTEM_PROMPT = """You answer questions about a document using ONLY the passages provided.
Rules:
- Use only facts from the passages. If they do not contain the answer, say "The document does not say."
- Cite the page for every fact like [p.6]. Use the page numbers shown in the passage headers.
- When passages connect (for example a light points to an error code, which points to a fix), follow the chain and explain it in order.
- Be concise: a short paragraph or a few bullet points."""

USAGE_FILE = config.DATA_DIR / "usage.json"


def answer(doc_folder: Path, question: str, mode: str, passages: list[Passage]) -> dict:
    """Return {answer, source, notice}. source is "llm", "cache" or "fallback"."""
    key = _cache_key(mode, question, passages)
    cache = _read_json(doc_folder / "answers_cache.json", {})
    if key in cache:
        return {"answer": cache[key], "source": "cache", "notice": None}

    if not config.OPENROUTER_API_KEY:
        return _fallback("No OPENROUTER_API_KEY in backend/.env, so showing the passages instead of a written answer.")
    if requests_used_today() >= config.DAILY_FREE_REQUESTS:
        return _fallback("Daily free AI limit reached (resets 05:30 IST). Showing the passages instead.")

    _count_request()
    try:
        response = httpx.post(
            config.OPENROUTER_URL,
            headers={
                "Authorization": f"Bearer {config.OPENROUTER_API_KEY}",
                "X-Title": "LinkRAG",
            },
            json={
                **_model_fields(),
                # Instructions go in the user message: some free models (e.g. Gemma on
                # some providers) reject a separate system message with a 400.
                "messages": [
                    {"role": "user",
                     "content": f"{SYSTEM_PROMPT}\n\n{_context(passages)}\n\nQuestion: {question}"},
                ],
            },
            timeout=90,
        )
    except httpx.HTTPError as error:
        return _fallback(f"Could not reach OpenRouter ({type(error).__name__}). Showing the passages instead.")

    if response.status_code != 200:
        return _fallback(_explain_status(response))

    try:
        body = response.json()
        text = body["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError, ValueError):
        return _fallback("OpenRouter returned an unexpected response. Showing the passages instead.")
    if not text:
        return _fallback("The model returned an empty answer. Showing the passages instead.")

    used_model = body.get("model", config.OPENROUTER_MODEL)
    cache[key] = text
    _write_json(doc_folder / "answers_cache.json", cache)
    return {"answer": text, "source": "llm", "notice": None, "model": used_model}


def requests_used_today() -> int:
    usage = _read_json(USAGE_FILE, {})
    return usage.get(_today(), 0)


# ---------------------------------------------------------------------- helpers
def _context(passages: list[Passage]) -> str:
    blocks = []
    for p in passages:
        pages = ", ".join(f"p.{n}" for n in p.pages)
        blocks.append(f"[{pages}] {p.title}\n{p.text}")
    return "Passages:\n\n" + "\n\n".join(blocks)


def _explain_status(response: httpx.Response) -> str:
    code = response.status_code
    if code == 401:
        return "OpenRouter rejected the API key (401). Check OPENROUTER_API_KEY in backend/.env."
    if code == 404:
        return (f"Model {', '.join(config.OPENROUTER_MODELS)} not available (404). "
                "Pick a current model ending in :free and set OPENROUTER_MODEL in backend/.env.")
    if code == 429:
        detail = _error_message(response)
        if "per-day" in detail.lower() or "free-models-per-day" in detail.lower():
            return "Your 50 free requests for today are used up (resets 05:30 IST). Showing the passages instead."
        return (f"The free model is busy right now (429: {detail}). Try again in a minute, "
                "or add a backup model to OPENROUTER_MODEL. Showing the passages instead.")
    return f"OpenRouter error {code}: {_error_message(response)}. Showing the passages instead."


def _model_fields() -> dict:
    """One model -> {"model": id}. Several -> {"models": [...]} so OpenRouter falls back in one request."""
    if len(config.OPENROUTER_MODELS) == 1:
        return {"model": config.OPENROUTER_MODELS[0]}
    return {"models": config.OPENROUTER_MODELS}


def _error_message(response: httpx.Response) -> str:
    """OpenRouter puts the reason in {"error": {"message": ...}}; fall back to raw text."""
    try:
        message = response.json()["error"]["message"]
    except (KeyError, TypeError, ValueError):
        message = response.text
    return " ".join(str(message).split())[:200] or "no details"


def _fallback(notice: str) -> dict:
    return {"answer": None, "source": "fallback", "notice": notice}


def _cache_key(mode: str, question: str, passages: list[Passage]) -> str:
    # Passages are part of the key, so re-processing a document never serves stale answers.
    raw = json.dumps([config.OPENROUTER_MODELS, mode, question.strip().lower(),
                      [(p.note_id, p.pages, p.text[:80]) for p in passages]])
    return hashlib.sha256(raw.encode()).hexdigest()[:24]


def _today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")  # OpenRouter resets at 00:00 UTC


def _count_request() -> None:
    usage = _read_json(USAGE_FILE, {})
    today = _today()
    _write_json(USAGE_FILE, {today: usage.get(today, 0) + 1})


def _read_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return default


def _write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
