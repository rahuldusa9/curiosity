from __future__ import annotations

import math
import numpy as np
import pytest

from ai.generation import _normalize_carousel_payload
from ai.validation import ContentQualityError, validate_carousel_payload, validate_discover_payload
from ml.evaluation import evaluate_ranker_on_scenario
from ml.feature_extraction import cosine_similarity, extract_interaction_features
from ml.train_ranker import build_training_dataset, train_and_evaluate
from ml.user_modelling import adaptive_vector_update, update_profile_from_events
from tests.test_api_and_security import sample_carousel_json, sample_discover_json


def test_validation_rejects_scripts_and_malformed_charts():
    bad_script = sample_discover_json()
    bad_script["blocks"][1]["text"] = "Check this <script>alert(1)</script> injection."
    with pytest.raises(ContentQualityError):
        validate_discover_payload(
            bad_script,
            concept_id="virtual_memory",
            language="en",
            generation_model="test/model",
        )

    bad_table = sample_discover_json()
    bad_table["blocks"].append(
        {
            "type": "table",
            "headers": ["Col A", "Col B"],
            "rows": [["only_one_cell"]],
        }
    )
    with pytest.raises(ContentQualityError):
        validate_discover_payload(
            bad_table,
            concept_id="virtual_memory",
            language="en",
            generation_model="test/model",
        )


def test_carousel_requires_exactly_10_unique_pages():
    valid = sample_carousel_json()
    carousel = validate_carousel_payload(
        valid, carousel_id="car_1234", language="en", generation_model="test/model"
    )
    assert len(carousel.pages) == 10

    valid["pages"].pop()
    with pytest.raises(ContentQualityError):
        validate_carousel_payload(
            valid, carousel_id="car_1234", language="en", generation_model="test/model"
        )


def test_feature_extraction_normalizes_by_estimated_reading_duration():
    engaged = extract_interaction_features(
        {
            "event_type": "dwell",
            "active_ms": 48000,
            "estimated_read_seconds": 45,
            "scroll_depth": 0.92,
            "is_revisit": False,
        }
    )
    very_long = extract_interaction_features(
        {
            "event_type": "dwell",
            "active_ms": 220000,
            "estimated_read_seconds": 45,
            "scroll_depth": 0.25,
            "is_revisit": False,
        }
    )
    quick_skip = extract_interaction_features(
        {
            "event_type": "quick_skip",
            "active_ms": 900,
            "estimated_read_seconds": 45,
            "scroll_depth": 0.05,
            "is_revisit": False,
        }
    )

    assert engaged.feedback_score > very_long.feedback_score
    assert quick_skip.feedback_score < 0
    assert abs(quick_skip.feedback_score) <= 0.25


def test_adaptive_vector_update_and_scenario_adaptation():
    econ_emb = [1.0, 0.0, 0.0, 0.0]
    ai_emb = [0.0, 1.0, 0.0, 0.0]
    hist_emb = [0.0, 0.0, 1.0, 0.0]

    concepts = [
        {
            "concept_id": "c_hist",
            "name": "Roman Institutions",
            "subject": "History",
            "difficulty": "intermediate",
            "embedding": hist_emb,
        },
        {
            "concept_id": "c_econ",
            "name": "Opportunity Cost",
            "subject": "Economics",
            "difficulty": "intermediate",
            "embedding": econ_emb,
        },
        {
            "concept_id": "c_ai",
            "name": "Gradient Descent",
            "subject": "Artificial Intelligence",
            "difficulty": "intermediate",
            "embedding": ai_emb,
        },
    ]

    profile = update_profile_from_events(
        profile=None,
        events=[
            {
                "concept_id": "c_econ",
                "subject": "Economics",
                "event_type": "dwell",
                "active_ms": 40000,
                "estimated_read_seconds": 40,
                "scroll_depth": 0.95,
                "is_revisit": True,
            }
        ],
        concept_embeddings={"c_econ": econ_emb, "c_ai": ai_emb, "c_hist": hist_emb},
        embedding_model="test-emb",
    )

    assert profile["short_term_vector"] is not None
    assert math.isclose(np.linalg.norm(profile["short_term_vector"]), 1.0, rel_tol=1e-5)
    assert cosine_similarity(profile["short_term_vector"], econ_emb) > 0.9

    # Subsequent shift toward AI
    shifted = adaptive_vector_update(
        profile["short_term_vector"], ai_emb, alpha=0.35, feedback=0.9
    )
    assert shifted is not None
    assert cosine_similarity(shifted, ai_emb) > 0.2

    metrics = evaluate_ranker_on_scenario(
        concepts=concepts,
        target_subjects={"Economics"},
        preferences={"explicit_interests": ["Economics"], "complexity": "intermediate"},
        profile=profile,
        short_term_vec=profile["short_term_vector"],
        long_term_vec=profile["long_term_vector"],
        k=2,
    )
    assert metrics["adaptive"].relevant_at_k >= metrics["baseline"].relevant_at_k


def test_offline_ranker_training_pipeline():
    # Synthetic interactions solely inside unit test to verify scikit-learn pipeline mechanics
    events = []
    for idx in range(70):
        positive = idx % 2 == 0
        events.append(
            {
                "event_type": "dwell" if positive else "quick_skip",
                "active_ms": 42000 if positive else 900,
                "estimated_read_seconds": 45,
                "scroll_depth": 0.9 if positive else 0.05,
                "is_revisit": positive and (idx % 4 == 0),
                "word_count": 200,
            }
        )
    X, y = build_training_dataset(events)
    assert len(X) == 70
    summary = train_and_evaluate(X, y)
    assert summary["best_model"] in ("logistic_regression", "hist_gradient_boosting")
    assert 0.5 <= summary["validation_roc_auc"] <= 1.0


def test_normalize_carousel_payload_handles_open_weight_aliases():
    raw_open_weight = {
        "pages": [
            {
                "page_title": f"Step {i + 1}: Quantum Link",
                "pedagogical_role": "Intuition",
                "design": "Minimalist high-contrast layout",
                "blocks": [
                    {
                        "type": "text",
                        "content": (
                            f"In stage {i + 1}, two tiny particles share a connected state so checking one "
                            "immediately tells you the state of the other no matter how far apart they sit."
                        ),
                    },
                    {
                        "type": "key_concept",
                        "content": "Measuring one particle reveals the paired outcome without sending a signal.",
                    },
                ],
            }
            for i in range(10)
        ]
    }
    normalized = _normalize_carousel_payload(
        raw_open_weight, topic="Quantum entanglement", difficulty="intermediate"
    )
    carousel = validate_carousel_payload(
        normalized, carousel_id="car_norm_1", language="en", generation_model="openai/gpt-oss-120b"
    )
    assert len(carousel.pages) == 10
    assert carousel.topic == "Quantum entanglement"
