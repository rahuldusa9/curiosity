from __future__ import annotations

from typing import Any

from ml.feature_extraction import cosine_similarity


def diversify_recommendations(
    ranked_candidates: list[dict[str, Any]],
    *,
    limit: int,
    exploration_ratio: float = 0.25,
    lambda_mmr: float = 0.72,
) -> list[dict[str, Any]]:
    """
    Stage 5: Maximal Marginal Relevance + controlled cross-subject exploration
    so users are never trapped inside a single narrow topic.
    """
    if len(ranked_candidates) <= limit:
        return ranked_candidates

    selected: list[dict[str, Any]] = []
    remaining = list(ranked_candidates)
    subject_counts: dict[str, int] = {}

    while remaining and len(selected) < limit:
        is_exploration_slot = (
            len(selected) > 0
            and exploration_ratio > 0
            and (len(selected) % max(2, int(round(1.0 / exploration_ratio))) == 0)
        )

        best_idx = 0
        best_mmr = float("-inf")

        for idx, cand in enumerate(remaining):
            rel = float(cand.get("rank_score", 0.0))
            subj = str(cand.get("subject", "General"))
            subj_penalty = 0.18 * subject_counts.get(subj, 0)

            max_sim = 0.0
            if selected and cand.get("embedding"):
                max_sim = max(
                    cosine_similarity(cand.get("embedding"), sel.get("embedding"))
                    for sel in selected
                    if sel.get("embedding")
                )

            if is_exploration_slot and subject_counts.get(subj, 0) == 0:
                mmr_score = (0.5 * rel) + 0.35 - (0.3 * max_sim)
            else:
                mmr_score = lambda_mmr * rel - (1.0 - lambda_mmr) * max_sim - subj_penalty

            if mmr_score > best_mmr:
                best_mmr = mmr_score
                best_idx = idx

        chosen = remaining.pop(best_idx)
        chosen_subj = str(chosen.get("subject", "General"))
        subject_counts[chosen_subj] = subject_counts.get(chosen_subj, 0) + 1
        selected.append(chosen)

    return selected
