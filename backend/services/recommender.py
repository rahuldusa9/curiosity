from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from ai.generation import GenerationService
from config import Settings, get_settings
from database.repositories import CuriosityRepository
from ml.diversity import diversify_recommendations
from ml.ranking import MultiObjectiveRanker
from ml.retrieval import CandidateRetriever
from ml.user_modelling import build_cold_start_vector
from schemas.api import FeedResponse
from schemas.content import DiscoverCard

logger = logging.getLogger(__name__)


class RecommenderService:
    """Executes the 7-stage Curiosity recommendation & content serving pipeline."""

    def __init__(
        self,
        repo: CuriosityRepository,
        generation: GenerationService,
        settings: Settings | None = None,
    ):
        self.repo = repo
        self.generation = generation
        self.settings = settings or get_settings()
        self.retriever = CandidateRetriever(repo, self.settings.embedding_model)
        self.ranker = MultiObjectiveRanker()

    async def get_personalized_feed(
        self,
        *,
        user_id: str,
        preferences: dict[str, Any],
        limit: int = 5,
        exclude_content_ids: list[str] | None = None,
        avoid_headings: list[str] | None = None,
    ) -> FeedResponse:
        excluded_cids = list(exclude_content_ids or [])
        profile = (await self.repo.get_user_profile(user_id)) or {}
        personalization_enabled = bool(preferences.get("personalization_enabled", True))

        short_vec = profile.get("short_term_vector") if personalization_enabled else None
        long_vec = profile.get("long_term_vector") if personalization_enabled else None

        # Stage 1 & 2: Candidate generation + Semantic retrieval
        candidates = await self.retriever.retrieve_candidates(
            short_term_vec=short_vec,
            long_term_vec=long_vec,
            preferences=preferences,
            profile=profile if personalization_enabled else {},
            limit=30,
        )

        # Cold-start seeding if embeddings exist on concepts
        if personalization_enabled and not short_vec and preferences.get("explicit_interests"):
            seed_vec = build_cold_start_vector(preferences["explicit_interests"], candidates)
            if seed_vec:
                short_vec = seed_vec
                long_vec = seed_vec

        # Avoid repeating concepts already shown in excluded_content_ids or recent exposure
        seen_concepts = set(profile.get("recent_concepts", [])[-12:])
        # Allow cycling back only if almost all candidates were exhausted
        if len(candidates) - len(seen_concepts) < limit:
            seen_concepts = set()

        # Stage 3: Filtering
        filtered = self.ranker.filter_candidates(
            candidates,
            preferences=preferences,
            excluded_concept_ids=seen_concepts,
        )
        if not filtered:
            filtered = self.ranker.filter_candidates(
                candidates, preferences=preferences, excluded_concept_ids=set()
            )

        # Stage 4: Ranking
        ranked = self.ranker.rank(
            filtered,
            short_term_vec=short_vec,
            long_term_vec=long_vec,
            preferences=preferences,
            profile=profile if personalization_enabled else {},
        )

        # Stage 5: Diversity
        selected_concepts = diversify_recommendations(ranked, limit=max(limit * 2, limit))

        # Stage 6: Generate fresh ephemeral Discover cards (not persisted to MongoDB)
        cards: list[DiscoverCard] = []
        seen_concept_ids: set[str] = set()
        generated_count = 0
        language = str(preferences.get("language", "en"))
        difficulty = str(preferences.get("complexity", "intermediate"))
        preferred_length = str(preferences.get("preferred_length", "balanced"))

        target_concepts = selected_concepts[:limit]
        stored_headings = list(profile.get("recent_headings") or [])
        combined_avoid = list(dict.fromkeys([*stored_headings, *(avoid_headings or [])]))[-20:]
        batch_results = await self.generation.generate_discover_batch(
            concepts=target_concepts,
            user_id=user_id,
            difficulty=difficulty,
            preferred_length=preferred_length,
            language=language,
            excluded_content_ids=list(excluded_cids),
            palette_offset=len(excluded_cids),
            avoid_topics=combined_avoid,
        )
        for card, _ in batch_results:
            if card.content_id not in excluded_cids and card.concept_id not in seen_concept_ids:
                cards.append(card)
                excluded_cids.append(card.content_id)
                seen_concept_ids.add(card.concept_id)
                generated_count += 1
        if cards:
            await self.repo.append_recent_headings(
                user_id, [c.concept for c in cards], keep=20
            )

        # Stage 7: Log recommendation impression record for offline evaluation
        if cards:
            try:
                await self.repo.log_recommendations(
                    {
                        "user_id": user_id,
                        "served_at": datetime.now(timezone.utc),
                        "concept_ids": [c.concept_id for c in cards],
                        "content_ids": [c.content_id for c in cards],
                        "personalization_enabled": personalization_enabled,
                    }
                )
            except Exception as exc:
                logger.warning("Failed to log recommendations: %s", exc)

        next_cursor = cards[-1].content_id if cards else None
        return FeedResponse(
            items=cards,
            next_cursor=next_cursor,
            has_more=True,
            generated_count=generated_count,
            reused_count=0,
        )
