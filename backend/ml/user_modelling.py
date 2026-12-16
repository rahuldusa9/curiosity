from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import numpy as np

from ml.feature_extraction import extract_interaction_features

SHORT_TERM_ALPHA = 0.35
LONG_TERM_ALPHA = 0.10


def normalize_vector(vec: np.ndarray) -> list[float]:
    norm = float(np.linalg.norm(vec))
    if norm <= 1e-12 or not np.isfinite(norm):
        return []
    return (vec / norm).astype(float).tolist()


def adaptive_vector_update(
    current_vec: list[float] | None,
    item_embedding: list[float] | None,
    *,
    alpha: float,
    feedback: float,
) -> list[float] | None:
    """
    Update user interest representation using:
    u_new = normalize((1 - alpha) * u_old + alpha * feedback * item_embedding)
    """
    if not item_embedding:
        return current_vec

    item_arr = np.asarray(item_embedding, dtype=np.float64)
    if np.linalg.norm(item_arr) <= 1e-12:
        return current_vec

    if not current_vec or len(current_vec) != len(item_embedding):
        if feedback <= 0:
            return current_vec
        return normalize_vector(item_arr)

    old_arr = np.asarray(current_vec, dtype=np.float64)
    # Conservative negative step so a few skips never invert the user vector
    effective_alpha = alpha * 0.45 if feedback < 0 else alpha
    updated = (1.0 - effective_alpha) * old_arr + effective_alpha * feedback * item_arr
    normed = normalize_vector(updated)
    return normed if normed else current_vec


def build_cold_start_vector(
    explicit_interests: list[str],
    concepts: list[dict[str, Any]],
) -> list[float] | None:
    if not explicit_interests:
        return None
    lowered = {i.strip().lower() for i in explicit_interests if i.strip()}
    matching_vecs = [
        c["embedding"]
        for c in concepts
        if isinstance(c.get("embedding"), list)
        and c["embedding"]
        and (
            str(c.get("subject", "")).lower() in lowered
            or any(tag in str(c.get("name", "")).lower() for tag in lowered)
        )
    ]
    if not matching_vecs:
        return None
    mean_vec = np.mean(np.asarray(matching_vecs, dtype=np.float64), axis=0)
    normed = normalize_vector(mean_vec)
    return normed or None


def update_profile_from_events(
    *,
    profile: dict[str, Any] | None,
    events: list[dict[str, Any]],
    concept_embeddings: dict[str, list[float]],
    embedding_model: str,
) -> dict[str, Any]:
    prof = dict(profile or {})

    # Reset vectors if stored under a different embedding model version
    if prof.get("embedding_model") and prof.get("embedding_model") != embedding_model:
        prof["short_term_vector"] = None
        prof["long_term_vector"] = None

    short_vec: list[float] | None = prof.get("short_term_vector")
    long_vec: list[float] | None = prof.get("long_term_vector")
    topic_stats: dict[str, dict[str, Any]] = dict(prof.get("topic_stats") or {})
    exposed_ids: list[str] = list(prof.get("exposed_concept_ids") or [])
    recent_concepts: list[str] = list(prof.get("recent_concepts") or [])
    total_interactions = int(prof.get("interaction_count") or 0)

    for ev in events:
        feats = extract_interaction_features(ev)
        cid = str(ev["concept_id"])
        subject = str(ev.get("subject", "General"))

        if cid not in exposed_ids:
            exposed_ids.append(cid)
        if cid in recent_concepts:
            recent_concepts.remove(cid)
        recent_concepts.append(cid)

        item_emb = concept_embeddings.get(cid)
        if item_emb and abs(feats.feedback_score) > 1e-4:
            short_vec = adaptive_vector_update(
                short_vec, item_emb, alpha=SHORT_TERM_ALPHA, feedback=feats.feedback_score
            )
            long_vec = adaptive_vector_update(
                long_vec, item_emb, alpha=LONG_TERM_ALPHA, feedback=feats.feedback_score
            )

        t_stat = dict(
            topic_stats.get(subject)
            or {"score": 0.0, "interaction_count": 0, "total_active_seconds": 0.0}
        )
        t_stat["interaction_count"] = int(t_stat["interaction_count"]) + 1
        t_stat["total_active_seconds"] = round(
            float(t_stat["total_active_seconds"]) + feats.active_reading_seconds, 2
        )
        # Running EMA of real interaction feedback
        prev_score = float(t_stat["score"])
        t_stat["score"] = round(0.75 * prev_score + 0.25 * feats.feedback_score, 4)
        topic_stats[subject] = t_stat
        total_interactions += 1

    return {
        "embedding_model": embedding_model,
        "short_term_vector": short_vec,
        "long_term_vector": long_vec,
        "topic_stats": topic_stats,
        "exposed_concept_ids": exposed_ids[-300:],
        "recent_concepts": recent_concepts[-30:],
        "interaction_count": total_interactions,
        "last_interaction_at": datetime.now(timezone.utc),
    }
