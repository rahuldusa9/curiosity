from __future__ import annotations

from typing import Any

from database.repositories import CuriosityRepository
from ml.user_modelling import build_cold_start_vector
from schemas.api import PreferencesUpdateRequest, UserPreferences

DEFAULT_PREFERENCES = UserPreferences()


def _normalize_interest(value: str) -> str:
    return " ".join(value.strip().split())[:60]


class PreferencesService:
    def __init__(self, repo: CuriosityRepository, embedding_model: str):
        self.repo = repo
        self.embedding_model = embedding_model

    async def get_or_create(self, user_id: str) -> UserPreferences:
        doc = await self.repo.get_preferences(user_id)
        if not doc:
            defaults = DEFAULT_PREFERENCES.model_dump()
            await self.repo.save_preferences(user_id, defaults)
            return DEFAULT_PREFERENCES
        return UserPreferences.model_validate(
            {k: v for k, v in doc.items() if k in UserPreferences.model_fields}
        )

    async def update_preferences(
        self, user_id: str, patch: PreferencesUpdateRequest
    ) -> UserPreferences:
        current = await self.get_or_create(user_id)
        data = current.model_dump()

        if patch.explicit_interests is not None:
            data["explicit_interests"] = list(
                dict.fromkeys(_normalize_interest(x) for x in patch.explicit_interests if x.strip())
            )
        if patch.add_interest:
            norm = _normalize_interest(patch.add_interest)
            if norm and norm not in data["explicit_interests"]:
                data["explicit_interests"].append(norm)
            data["excluded_subjects"] = [
                s for s in data["excluded_subjects"] if s.lower() != norm.lower()
            ]
        if patch.remove_interest:
            norm_lower = patch.remove_interest.strip().lower()
            data["explicit_interests"] = [
                s for s in data["explicit_interests"] if s.lower() != norm_lower
            ]
        if patch.excluded_subjects is not None:
            data["excluded_subjects"] = list(
                dict.fromkeys(_normalize_interest(x) for x in patch.excluded_subjects if x.strip())
            )
        if patch.subject_weights is not None:
            data["subject_weights"] = {
                _normalize_interest(k): max(0.3, min(1.8, float(v)))
                for k, v in patch.subject_weights.items()
            }
        if patch.subject_feedback is not None:
            subj, direction = patch.subject_feedback
            clean_subj = _normalize_interest(subj)
            weights = dict(data["subject_weights"])
            if direction == "more":
                weights[clean_subj] = 1.35
                data["excluded_subjects"] = [
                    s for s in data["excluded_subjects"] if s.lower() != clean_subj.lower()
                ]
            elif direction == "less":
                weights[clean_subj] = 0.5
            else:
                weights.pop(clean_subj, None)
            data["subject_weights"] = weights

        if patch.complexity is not None:
            data["complexity"] = patch.complexity
        if patch.preferred_length is not None:
            data["preferred_length"] = patch.preferred_length
        if patch.language is not None:
            data["language"] = patch.language.strip().lower()[:10]
        if patch.personalization_enabled is not None:
            data["personalization_enabled"] = patch.personalization_enabled
        if patch.onboarding_completed is not None:
            data["onboarding_completed"] = patch.onboarding_completed

        await self.repo.save_preferences(user_id, data)
        await self._refresh_cold_start_if_empty(user_id, data["explicit_interests"])
        return UserPreferences.model_validate(data)

    async def _refresh_cold_start_if_empty(
        self, user_id: str, explicit_interests: list[str]
    ) -> None:
        profile = await self.repo.get_user_profile(user_id)
        if profile and profile.get("interaction_count", 0) > 0:
            return
        concepts = await self.repo.find_concepts(limit=100)
        seed_vec = build_cold_start_vector(explicit_interests, concepts)
        if seed_vec:
            await self.repo.save_user_profile(
                user_id,
                {
                    "embedding_model": self.embedding_model,
                    "short_term_vector": seed_vec,
                    "long_term_vector": seed_vec,
                    "topic_stats": (profile or {}).get("topic_stats", {}),
                    "exposed_concept_ids": (profile or {}).get("exposed_concept_ids", []),
                    "recent_concepts": (profile or {}).get("recent_concepts", []),
                    "interaction_count": 0,
                },
            )
