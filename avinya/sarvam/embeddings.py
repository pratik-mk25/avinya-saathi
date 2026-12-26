"""Sarvam Token Factory Embeddings API (embeddinggemma-2) with required task prefixes."""

from __future__ import annotations

import hashlib
import json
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

    Vectors are cached to disk so repeated restarts and eval runs do not re-bill credits.
    """

    def __init__(self):
        self._cache_path = settings.writable_storage_dir / "embeddings_cache.json"
        self._bundled_json_path = settings.storage_dir / "embeddings_cache.json"
        self._bundled_npz_path = settings.storage_dir / "embeddings_cache.npz"
        self._cache: dict[str, list[float]] = {}
        self._loaded = False

    def _load_cache(self) -> None:
        if self._loaded:
            return
        self._loaded = True
        # 1. Load compact bundled float16 NPZ cache first (fast serverless cold start, ₹0 re-embed)
        if self._bundled_npz_path.exists():
            try:
                data = np.load(self._bundled_npz_path, allow_pickle=False)
                keys = data["keys"].tolist()
                vecs = data["vectors"].astype(np.float32)
                for k, v in zip(keys, vecs):
                    self._cache[str(k)] = v.tolist()
            except Exception:
                pass
        # 2. Overlay local JSON cache if present
        for path in (self._bundled_json_path, self._cache_path):
            if path.exists():
                try:
                    self._cache.update(json.loads(path.read_text(encoding="utf-8")))
                except Exception:
                    pass

    def _save_cache(self) -> None:
        try:
            self._cache_path.parent.mkdir(parents=True, exist_ok=True)
            self._cache_path.write_text(json.dumps(self._cache), encoding="utf-8")
        except OSError:
            pass

    @staticmethod
    def _cache_key(text: str) -> str:
        return hashlib.sha256(f"{settings.embedding_model}:{text}".encode("utf-8")).hexdigest()[:24]

    def embed_documents(self, texts: Sequence[str], titles: Sequence[str] | None = None) -> np.ndarray:
        if not texts:
            return np.zeros((0, 1), dtype=np.float32)

        prefixed = []
        for i, text in enumerate(texts):
            title = titles[i] if titles and i < len(titles) and titles[i] else "none"
            prefixed.append(f"title: {title} | text: {text[:2500]}")

        if settings.is_live:
            self._load_cache()
            keys = [self._cache_key(p) for p in prefixed]
            missing_indices = [i for i, k in enumerate(keys) if k not in self._cache]
            if missing_indices:
                client = get_openai_v2_client(timeout=60.0)
                # Batch in chunks of 32 for clean Token Factory latency
                for start in range(0, len(missing_indices), 32):
                    batch_idxs = missing_indices[start : start + 32]
                    batch_inputs = [prefixed[i] for i in batch_idxs]
                    resp = client.embeddings.create(model=settings.embedding_model, input=batch_inputs)
                    for idx, item in zip(batch_idxs, resp.data):
                        self._cache[keys[idx]] = list(item.embedding)
                self._save_cache()
            vectors = np.array([self._cache[k] for k in keys], dtype=np.float32)
            return self._normalize(vectors)

        return self._local_hash_embeddings(texts)

    def embed_query(self, query: str) -> np.ndarray:
        prefixed = f"task: search result | query: {query[:1500]}"
        if settings.is_live:
            self._load_cache()
            key = self._cache_key(prefixed)
            if key not in self._cache:
                client = get_openai_v2_client(timeout=30.0)
                resp = client.embeddings.create(model=settings.embedding_model, input=[prefixed])
                self._cache[key] = list(resp.data[0].embedding)
                self._save_cache()
            vec = np.array(self._cache[key], dtype=np.float32)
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
