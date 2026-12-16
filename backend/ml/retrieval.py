from __future__ import annotations

from typing import Any

from database.repositories import CuriosityRepository
from ml.concepts_seed import CONCEPT_TAXONOMY
from ml.feature_extraction import cosine_similarity


class CandidateRetriever:
    """Stage 1 & 2: Concept graph expansion + MongoDB Vector Search / cosine retrieval."""

    def __init__(self, repo: CuriosityRepository, embedding_model: str):
        self.repo = repo
        self.embedding_model = embedding_model

    async def ensure_seed_concepts(self) -> list[dict[str, Any]]:
        existing = await self.repo.find_concepts(limit=200)
        if existing:
            return existing
        for item in CONCEPT_TAXONOMY:
            await self.repo.upsert_concept(
                {
                    **item,
                    "name_lower": item["name"].lower(),
                }
            )
        return await self.repo.find_concepts(limit=200)

    async def retrieve_candidates(
        self,
        *,
        short_term_vec: list[float] | None,
        long_term_vec: list[float] | None,
        preferences: dict[str, Any],
        profile: dict[str, Any],
        limit: int = 30,
    ) -> list[dict[str, Any]]:
        all_concepts = await self.ensure_seed_concepts()
        excluded_subjects = {s.lower() for s in preferences.get("excluded_subjects", [])}

        # Stage 1: Explicit + graph neighbors + general concept pool
        candidate_map: dict[str, dict[str, Any]] = {}
        for c in all_concepts:
            if str(c.get("subject", "")).lower() in excluded_subjects:
                continue
            candidate_map[c["concept_id"]] = c

        # Prioritize graph neighbors of recently engaged concepts
        recent_ids = set(profile.get("recent_concepts", [])[-5:])
        for c in all_concepts:
            if c["concept_id"] in recent_ids:
                for rel_id in c.get("related_concepts", []):
                    if rel_id in candidate_map:
                        candidate_map[rel_id] = {
                            **candidate_map[rel_id],
                            "graph_boost": 0.15,
                        }

        # Stage 2: Vector Search (Atlas primary + exact cosine fallback)
        query_vec = short_term_vec or long_term_vec
        if query_vec:
            atlas_hits = await self.repo.vector_search_concepts(
                query_vector=query_vec,
                embedding_model=self.embedding_model,
                excluded_subjects=list(preferences.get("excluded_subjects", [])),
                limit=limit,
            )
            if atlas_hits:
                for hit in atlas_hits:
                    cid = hit["concept_id"]
                    base = candidate_map.get(cid, hit)
                    candidate_map[cid] = {**base, "vector_score": hit.get("vector_score", 0.0)}
            else:
                # Bounded exact cosine fallback for development / small datasets
                for cid, c in list(candidate_map.items()):
                    if c.get("embedding_model") == self.embedding_model and c.get("embedding"):
                        candidate_map[cid] = {
                            **c,
                            "vector_score": cosine_similarity(query_vec, c["embedding"]),
                        }

        return list(candidate_map.values())
