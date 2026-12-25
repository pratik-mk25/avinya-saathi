"""Sarvam Token Factory Embeddings API (embeddinggemma-2) with required task prefixes."""

from __future__ import annotations

import hashlib
import math
from typing import Sequence

import numpy as np

from avinya.config import settings
from .client import get_openai_v2_client


class EmbeddingsService:
    """Computes normalized semantic embeddings via Sarvam Token Factory (embeddinggemma-2).

    Per Sarvam docs, EmbeddingGemma 2 requires task prefixes:
    - Documents: 'title: none | text: <doc>'
    - Queries:   'task: search result | query: <query>'
    """

    def embed_documents(self, texts: Sequence[str], titles: Sequence[str] | None = None) -> np.ndarray:
        if not texts:
            return np.zeros((0, 1), dtype=np.float32)

        prefixed = []
        for i, text in enumerate(texts):
            title = titles[i] if titles and i < len(titles) and titles[i] else "none"
            prefixed.append(f"title: {title} | text: {text[:2500]}")

        if settings.is_live:
            client = get_openai_v2_client(timeout=45.0)
            resp = client.embeddings.create(model=settings.embedding_model, input=prefixed)
            vectors = np.array([item.embedding for item in resp.data], dtype=np.float32)
            return self._normalize(vectors)

        return self._local_hash_embeddings(texts)

    def embed_query(self, query: str) -> np.ndarray:
        prefixed = f"task: search result | query: {query[:1500]}"
        if settings.is_live:
            client = get_openai_v2_client(timeout=30.0)
            resp = client.embeddings.create(model=settings.embedding_model, input=[prefixed])
            vec = np.array(resp.data[0].embedding, dtype=np.float32)
            norm = np.linalg.norm(vec)
            return vec / norm if norm > 0 else vec

        return self._local_hash_embeddings([query])[0]

    @staticmethod
    def _normalize(matrix: np.ndarray) -> np.ndarray:
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return matrix / norms

    STOPWORDS = {
        "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
        "what", "when", "where", "which", "who", "whom", "how", "can", "may", "will",
        "have", "has", "had", "does", "did", "not", "but", "into", "about", "under",
        "your", "our", "their", "they", "them", "you", "she", "him", "her", "its",
        "all", "any", "get", "got", "due", "more", "than", "also", "only", "must",
    }

    @classmethod
    def _local_hash_embeddings(cls, texts: Sequence[str], dim: int = 256) -> np.ndarray:
        """Deterministic lightweight token fallback ONLY when running without SARVAM_API_KEY."""
        mat = np.zeros((len(texts), dim), dtype=np.float32)
        for row_idx, text in enumerate(texts):
            tokens = [
                t.strip(".,?!:;()[]\"'—-").lower()
                for t in text.split()
            ]
            tokens = [t for t in tokens if len(t) > 2 and t not in cls.STOPWORDS]
            for tok in tokens:
                digest = int(hashlib.blake2b(tok.encode("utf-8"), digest_size=4).hexdigest(), 16)
                mat[row_idx, digest % dim] += 1.0
            norm = math.sqrt(float(np.dot(mat[row_idx], mat[row_idx])))
            if norm > 0:
                mat[row_idx] /= norm
        return mat
