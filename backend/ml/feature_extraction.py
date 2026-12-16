from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class InteractionFeatures:
    active_reading_seconds: float
    normalized_reading_time: float
    scroll_depth: float
    is_quick_skip: bool
    is_revisit: bool
    feedback_score: float


def extract_interaction_features(event: dict[str, Any]) -> InteractionFeatures:
    """
    Convert a raw interaction document into bounded numerical features.

    Note: Longer reading duration does NOT monotonically imply positive interest
    (it can reflect difficulty, distraction, or confusion), so normalized time peaks
    around 0.8x-1.6x of estimated reading time and decays gently above 2.5x.
    """
    active_seconds = max(0.0, float(event.get("active_ms", 0)) / 1000.0)
    estimated_secs = max(10.0, float(event.get("estimated_read_seconds", 45)))
    scroll_depth = max(0.0, min(1.0, float(event.get("scroll_depth", 0.0))))
    event_type = str(event.get("event_type", "dwell"))
    is_revisit = bool(event.get("is_revisit", False)) or event_type == "revisit"
    is_quick_skip = event_type == "quick_skip" or (
        active_seconds < 2.2 and scroll_depth < 0.2 and not is_revisit
    )

    normalized_time = min(4.0, active_seconds / estimated_secs)

    if event_type == "impression" and active_seconds < 1.0:
        feedback = 0.0
    elif is_quick_skip:
        # Conservative negative feedback so accidental skips never destroy an entire topic
        feedback = -0.18
    else:
        # Sweet-spot engagement curve: peaks around normalized_time ~= 1.15
        dwell_component = math.exp(-((normalized_time - 1.15) ** 2) / 1.4)
        if normalized_time < 0.25:
            dwell_component *= 0.35
        depth_component = 0.35 * scroll_depth
        revisit_bonus = 0.25 if is_revisit else 0.0
        raw_score = 0.55 * dwell_component + depth_component + revisit_bonus
        feedback = max(-0.25, min(1.0, raw_score))

    return InteractionFeatures(
        active_reading_seconds=active_seconds,
        normalized_reading_time=normalized_time,
        scroll_depth=scroll_depth,
        is_quick_skip=is_quick_skip,
        is_revisit=is_revisit,
        feedback_score=feedback,
    )


def cosine_similarity(vec_a: list[float] | None, vec_b: list[float] | None) -> float:
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    import numpy as np

    a = np.asarray(vec_a, dtype=np.float32)
    b = np.asarray(vec_b, dtype=np.float32)
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom <= 1e-12:
        return 0.0
    return float(np.dot(a, b) / denom)


def build_candidate_features(
    *,
    concept: dict[str, Any],
    short_term_vec: list[float] | None,
    long_term_vec: list[float] | None,
    preferences: dict[str, Any],
    profile: dict[str, Any],
) -> dict[str, float]:
    emb = concept.get("embedding")
    sim_short = cosine_similarity(short_term_vec, emb)
    sim_long = cosine_similarity(long_term_vec, emb)

    subject = str(concept.get("subject", "General"))
    explicit_interests = [s.lower() for s in preferences.get("explicit_interests", [])]
    subject_weights = {
        k.lower(): float(v) for k, v in (preferences.get("subject_weights") or {}).items()
    }

    explicit_match = 1.0 if subject.lower() in explicit_interests else 0.0
    if not explicit_match:
        name_lower = str(concept.get("name", "")).lower()
        if any(tag in name_lower or tag in str(concept.get("description", "")).lower() for tag in explicit_interests):
            explicit_match = 0.7

    subject_weight = subject_weights.get(subject.lower(), 1.0)
    topic_stats = (profile.get("topic_stats") or {}).get(subject, {})
    exposure_count = float(topic_stats.get("interaction_count", 0))
    topic_affinity = float(topic_stats.get("score", 0.0))

    exposed_ids: list[str] = profile.get("exposed_concept_ids", [])
    recent_ids = set(exposed_ids[-15:])
    novelty = 0.15 if concept["concept_id"] in recent_ids else (0.55 if concept["concept_id"] in exposed_ids else 1.0)

    diff_map = {"beginner": 0, "intermediate": 1, "advanced": 2}
    user_diff = diff_map.get(str(preferences.get("complexity", "intermediate")), 1)
    item_diff = diff_map.get(str(concept.get("difficulty", "intermediate")), 1)
    diff_distance = abs(user_diff - item_diff)
    difficulty_suitability = 1.0 if diff_distance == 0 else (0.65 if diff_distance == 1 else 0.25)

    return {
        "sim_short": sim_short,
        "sim_long": sim_long,
        "explicit_match": explicit_match,
        "subject_weight": subject_weight,
        "topic_affinity": topic_affinity,
        "exposure_count": exposure_count,
        "novelty": novelty,
        "difficulty_suitability": difficulty_suitability,
    }
