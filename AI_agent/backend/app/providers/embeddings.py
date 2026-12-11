"""Embedding providers. Hash provider is deterministic and offline-safe for demos/tests."""

from __future__ import annotations

import hashlib
import re
import struct
from abc import ABC, abstractmethod

import numpy as np

from app.config import get_settings

_TOKEN_RE = re.compile(r"[a-z0-9]+", re.I)


def pack_embedding(vec: np.ndarray) -> bytes:
    arr = np.asarray(vec, dtype=np.float32).reshape(-1)
    return arr.tobytes()


def unpack_embedding(blob: bytes | None) -> np.ndarray | None:
    if blob is None:
        return None
    return np.frombuffer(blob, dtype=np.float32).copy()


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


class EmbeddingProvider(ABC):
    dim: int
    model_name: str

    @abstractmethod
    def embed(self, texts: list[str]) -> list[np.ndarray]:
        raise NotImplementedError

    def embed_one(self, text: str) -> np.ndarray:
        return self.embed([text])[0]


class HashEmbeddingProvider(EmbeddingProvider):
    """Deterministic bag-of-tokens hashing into fixed dims. Labeled non-neural."""

    def __init__(self, dim: int = 384, model_name: str = "hash-bow-v1"):
        self.dim = dim
        self.model_name = model_name

    def _token_index(self, token: str) -> int:
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        return int.from_bytes(digest[:4], "little") % self.dim

    def embed(self, texts: list[str]) -> list[np.ndarray]:
        out: list[np.ndarray] = []
        for text in texts:
            vec = np.zeros(self.dim, dtype=np.float32)
            tokens = _TOKEN_RE.findall(text.lower())
            if not tokens:
                out.append(vec)
                continue
            for tok in tokens:
                idx = self._token_index(tok)
                sign = 1.0 if hashlib.md5(tok.encode()).digest()[0] % 2 == 0 else -1.0
                vec[idx] += sign
            norm = np.linalg.norm(vec)
            if norm > 0:
                vec /= norm
            out.append(vec)
        return out


class SentenceTransformerProvider(EmbeddingProvider):
    def __init__(self, model_name: str = "all-MiniLM-L6-v2", dim: int = 384):
        from sentence_transformers import SentenceTransformer

        self.model_name = model_name
        self.dim = dim
        self._model = SentenceTransformer(model_name)

    def embed(self, texts: list[str]) -> list[np.ndarray]:
        vectors = self._model.encode(texts, normalize_embeddings=True)
        return [np.asarray(v, dtype=np.float32) for v in vectors]


_provider: EmbeddingProvider | None = None


def get_embedding_provider() -> EmbeddingProvider:
    global _provider
    if _provider is not None:
        return _provider
    settings = get_settings()
    if settings.embedding_provider == "sentence-transformers":
        try:
            _provider = SentenceTransformerProvider(
                settings.embedding_model, settings.embedding_dim
            )
        except Exception:
            # Never silently send data externally; fall back to local hash.
            _provider = HashEmbeddingProvider(settings.embedding_dim)
    else:
        _provider = HashEmbeddingProvider(settings.embedding_dim)
    return _provider


def approximate_token_count(text: str) -> int:
    return max(1, len(_TOKEN_RE.findall(text)))
