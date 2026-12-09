"""Step 1c: turn text into vectors (lists of numbers that capture meaning).

Texts with similar meaning get vectors that point in a similar direction, so
"battery overheating" ends up close to "thermal shutdown" even with no shared words.
"""

from functools import lru_cache

import numpy as np
from fastembed import TextEmbedding

from .config import EMBED_MODEL


@lru_cache(maxsize=1)
def _model() -> TextEmbedding:
    # Loaded once and reused; the first call downloads the model.
    return TextEmbedding(model_name=EMBED_MODEL)


def embed(texts: list[str]) -> np.ndarray:
    """Return one unit-length vector per text, shape (len(texts), dim)."""
    vectors = np.array(list(_model().embed(texts)), dtype=np.float32)
    return _normalize(vectors)


def embed_query(text: str) -> np.ndarray:
    # bge models work best when queries get this instruction prefix.
    vector = np.array(list(_model().query_embed([text])), dtype=np.float32)
    return _normalize(vector)[0]


def _normalize(vectors: np.ndarray) -> np.ndarray:
    # With unit-length vectors, cosine similarity is just a dot product.
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / np.clip(norms, 1e-12, None)
