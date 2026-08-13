"""Embeddings: sentence-transformers when installed, deterministic hashed
bag-of-words otherwise.

The fallback is not cosmetic — it makes lecture-scoped retrieval, grounding
thresholds and refusal behaviour fully testable with zero models downloaded.
Two texts sharing vocabulary land near each other; unrelated texts do not.
"""

from __future__ import annotations

import hashlib
import math

from app.core.config import get_settings
from app.db.base import EMBEDDING_DIM
from app.services.tokenize import tokens as tokenize

_model = None
_model_failed = False


def _load_model():
    global _model, _model_failed
    if _model is not None or _model_failed:
        return _model
    try:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer(get_settings().EMBEDDING_MODEL)
    except Exception:
        _model_failed = True
    return _model


def _hashed_embedding(text: str) -> list[float]:
    vec = [0.0] * EMBEDDING_DIM
    for token in tokenize(text):
        digest = hashlib.md5(token.encode()).digest()
        idx = int.from_bytes(digest[:4], "little") % EMBEDDING_DIM
        sign = 1.0 if digest[4] % 2 == 0 else -1.0
        vec[idx] += sign
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def embed(text: str) -> list[float]:
    model = _load_model()
    if model is not None:
        return [float(x) for x in model.encode(text, normalize_embeddings=True)]
    return _hashed_embedding(text)


def model_available() -> bool:
    return _load_model() is not None


def cosine(a: list[float], b: list[float]) -> float:
    num = sum(x * y for x, y in zip(a, b))
    da = math.sqrt(sum(x * x for x in a)) or 1.0
    db = math.sqrt(sum(y * y for y in b)) or 1.0
    return num / (da * db)
