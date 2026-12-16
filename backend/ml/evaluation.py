from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ml.diversity import diversify_recommendations
from ml.ranking import MultiObjectiveRanker


@dataclass(slots=True)
class EvaluationMetrics:
    strategy: str
    relevant_at_k: float
    subject_diversity: int
    repetition_rate: float


def evaluate_ranker_on_scenario(
    *,
    concepts: list[dict[str, Any]],
    target_subjects: set[str],
    preferences: dict[str, Any],
    profile: dict[str, Any],
    short_term_vec: list[float] | None,
    long_term_vec: list[float] | None,
    k: int = 5,
) -> dict[str, EvaluationMetrics]:
    """Compare non-personalized baseline vs. explicit-interest vs. behaviour-adaptive ranking."""
    # 1. Non-personalized baseline (taxonomy order)
    baseline = concepts[:k]

    # 2. Explicit-only ranking (vectors zeroed out)
    ranker = MultiObjectiveRanker()
    explicit_ranked = ranker.rank(
        concepts,
        short_term_vec=None,
        long_term_vec=None,
        preferences=preferences,
        profile={"exposed_concept_ids": [], "topic_stats": {}},
    )
    explicit_top = diversify_recommendations(explicit_ranked, limit=k)

    # 3. Behaviour-adaptive semantic ranking
    adaptive_ranked = ranker.rank(
        concepts,
        short_term_vec=short_term_vec,
        long_term_vec=long_term_vec,
        preferences=preferences,
        profile=profile,
    )
    adaptive_top = diversify_recommendations(adaptive_ranked, limit=k)

    def _compute(name: str, items: list[dict[str, Any]]) -> EvaluationMetrics:
        hits = sum(1 for i in items if i.get("subject") in target_subjects)
        subjects = {str(i.get("subject")) for i in items}
        seen = set(profile.get("exposed_concept_ids", []))
        repeats = sum(1 for i in items if i["concept_id"] in seen)
        denom = max(len(items), 1)
        return EvaluationMetrics(
            strategy=name,
            relevant_at_k=round(hits / denom, 4),
            subject_diversity=len(subjects),
            repetition_rate=round(repeats / denom, 4),
        )

    return {
        "baseline": _compute("non_personalized_baseline", baseline),
        "explicit": _compute("explicit_interest", explicit_top),
        "adaptive": _compute("behaviour_adaptive_semantic", adaptive_top),
    }
