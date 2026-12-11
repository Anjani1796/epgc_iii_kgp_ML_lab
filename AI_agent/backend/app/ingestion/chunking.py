from __future__ import annotations

import hashlib
import re

from app.config import get_settings
from app.providers.embeddings import approximate_token_count

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


def stable_chunk_id(document_id: str, version: str, section: str, ordinal: int) -> str:
    raw = f"{document_id}|{version}|{section}|{ordinal}"
    digest = hashlib.sha1(raw.encode()).hexdigest()[:12]
    return f"{document_id}:{version}:{section}:{ordinal}:{digest}"


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def chunk_text(text: str) -> list[tuple[int, str, int]]:
    """Return list of (ordinal, chunk_text, token_count) with overlap."""
    settings = get_settings()
    target = settings.chunk_target_tokens
    overlap = settings.chunk_overlap_tokens

    words = text.split()
    if not words:
        return []

    # Approximate tokens as words for chunking windows
    chunks: list[tuple[int, str, int]] = []
    start = 0
    ordinal = 0
    step = max(1, target - overlap)
    while start < len(words):
        end = min(len(words), start + target)
        piece = " ".join(words[start:end]).strip()
        if piece:
            chunks.append((ordinal, piece, approximate_token_count(piece)))
            ordinal += 1
        if end >= len(words):
            break
        start += step
    return chunks
