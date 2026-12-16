from __future__ import annotations

import hashlib
from typing import Any

import numpy as np

from config import Settings, get_settings
from database.repositories import CuriosityRepository

_LOCAL_MODEL = "local-charngram-v1"
_LOCAL_DIMS = 256


def _local_semantic_projection(text: str, dims: int = _LOCAL_DIMS) -> list[float]:
    """Deterministic normalized character-trigram + word projection for semantic similarity."""
    vec = np.zeros(dims, dtype=np.float64)
    for tok in " ".join(text.lower().split()).split():
        h = int.from_bytes(hashlib.blake2b(tok.encode("utf-8"), digest_size=4).digest(), "little")
        vec[h % dims] += 2.0
        for i in range(max(0, len(tok) - 2)):
            tri = tok[i : i + 3]
            th = int.from_bytes(hashlib.blake2b(tri.encode("utf-8"), digest_size=4).digest(), "little")
            vec[th % dims] += 1.0
    norm = float(np.linalg.norm(vec))
    if norm > 1e-12:
        vec /= norm
    return vec.astype(float).tolist()


class EmbeddingService:
    """Computes and caches deterministic semantic vectors for concepts and queries."""

    def __init__(
        self,
        repo: CuriosityRepository,
        client: Any = None,
        settings: Settings | None = None,
    ):
        self.repo = repo
        self.settings = settings or get_settings()

    @staticmethod
    def concept_embedding_text(name: str, subject: str, description: str) -> str:
        return f"{name} ({subject}): {description}".strip()

    def active_model_for_vectors(self, vectors: dict[str, list[float]]) -> str:
        return self.settings.embedding_model

    async def ensure_concept_embeddings(
        self,
        concepts: list[dict[str, Any]],
        user_id: str | None = None,
    ) -> dict[str, list[float]]:
        result: dict[str, list[float]] = {}
        dims = self.settings.embedding_dimensions
        for c in concepts:
            cid = c["concept_id"]
            emb = c.get("embedding")
            if isinstance(emb, list) and len(emb) == dims and c.get("embedding_model") == _LOCAL_MODEL:
                result[cid] = emb
            else:
                text = self.concept_embedding_text(
                    c.get("name", cid),
                    c.get("subject", "General"),
                    c.get("description", c.get("name", "")),
                )
                result[cid] = _local_semantic_projection(text, dims=dims)
        return result

    async def embed_query(self, text: str, user_id: str | None = None) -> list[float]:
        return _local_semantic_projection(text, dims=self.settings.embedding_dimensions)
