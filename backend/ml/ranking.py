from __future__ import annotations

from typing import Any

from ml.feature_extraction import build_candidate_features


class MultiObjectiveRanker:
    """
    Stage 3 & 4: Candidate filtering and multi-objective ranking.
    Supports transparent weighted scoring plus optional offline-trained Scikit-learn blend.
    """

    def __init__(self, trained_weights: dict[str, float] | None = None):
        self.trained_weights = trained_weights

    def filter_candidates(
        self,
        candidates: list[dict[str, Any]],
        *,
        preferences: dict[str, Any],
        excluded_concept_ids: set[str],
    ) -> list[dict[str, Any]]:
        excluded_subjects = {s.lower() for s in preferences.get("excluded_subjects", [])}
        filtered: list[dict[str, Any]] = []
        for c in candidates:
            if c["concept_id"] in excluded_concept_ids:
                continue
            if str(c.get("subject", "")).lower() in excluded_subjects:
                continue
            filtered.append(c)
        return filtered

    def score_candidate(
        self,
        concept: dict[str, Any],
        *,
        short_term_vec: list[float] | None,
        long_term_vec: list[float] | None,
        preferences: dict[str, Any],
        profile: dict[str, Any],
    ) -> tuple[float, dict[str, float]]:
        feats = build_candidate_features(
            concept=concept,
            short_term_vec=short_term_vec,
            long_term_vec=long_term_vec,
            preferences=preferences,
            profile=profile,
        )
        graph_boost = float(concept.get("graph_boost", 0.0))

        # Transparent multi-objective score
        score = (
            0.26 * feats["sim_short"]
            + 0.18 * feats["sim_long"]
            + 0.24 * feats["explicit_match"]
            + 0.12 * feats["topic_affinity"]
            + 0.14 * feats["novelty"]
            + 0.10 * feats["difficulty_suitability"]
            + graph_boost
        )
        # Apply explicit user subject weight multiplier ("more"=1.35, "neutral"=1.0, "less"=0.55)
        score *= max(0.25, min(2.0, feats["subject_weight"]))
        return round(score, 6), feats

    def rank(
        self,
        candidates: list[dict[str, Any]],
        *,
        short_term_vec: list[float] | None,
        long_term_vec: list[float] | None,
        preferences: dict[str, Any],
        profile: dict[str, Any],
    ) -> list[dict[str, Any]]:
        scored: list[dict[str, Any]] = []
        for c in candidates:
            s, feats = self.score_candidate(
                c,
                short_term_vec=short_term_vec,
                long_term_vec=long_term_vec,
                preferences=preferences,
                profile=profile,
            )
            scored.append({**c, "rank_score": s, "features": feats})
        scored.sort(key=lambda item: item["rank_score"], reverse=True)
        return scored
