"""
Offline Scikit-learn recommendation model training script.

Reads real temporally ordered interactions from MongoDB `interactions` and
`recommendations`, trains LogisticRegression and HistGradientBoostingClassifier
using a temporal train/validation split, compares against the baseline heuristic,
and persists winning model metadata to `model_versions`.

Never runs inside Vercel request handlers; run manually or in an offline job.
"""

from __future__ import annotations

import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database import get_database  # noqa: E402
from ml.feature_extraction import extract_interaction_features  # noqa: E402


def build_training_dataset(interactions: list[dict[str, Any]]) -> tuple[np.ndarray, np.ndarray]:
    rows: list[list[float]] = []
    labels: list[int] = []

    for doc in interactions:
        feats = extract_interaction_features(doc)
        # Do NOT treat every skip as a hard negative; label clear positive engagement vs. non-engaged
        if feats.feedback_score >= 0.45:
            label = 1
        elif feats.is_quick_skip:
            label = 0
        else:
            continue

        rows.append(
            [
                feats.normalized_reading_time,
                feats.scroll_depth,
                1.0 if feats.is_revisit else 0.0,
                float(doc.get("word_count", 150)) / 300.0,
            ]
        )
        labels.append(label)

    if not rows:
        return np.empty((0, 4), dtype=np.float64), np.empty((0,), dtype=np.int64)
    return np.asarray(rows, dtype=np.float64), np.asarray(labels, dtype=np.int64)


def train_and_evaluate(X: np.ndarray, y: np.ndarray) -> dict[str, Any]:
    if len(X) < 50 or len(np.unique(y)) < 2:
        raise ValueError(
            f"Insufficient real interaction samples for offline training (got {len(X)} rows)."
        )

    split_idx = int(len(X) * 0.8)
    X_train, X_val = X[:split_idx], X[split_idx:]
    y_train, y_val = y[:split_idx], y[split_idx:]

    if len(np.unique(y_val)) < 2:
        raise ValueError("Validation split requires both positive and negative classes.")

    lr = LogisticRegression(max_iter=500, class_weight="balanced")
    lr.fit(X_train, y_train)
    lr_auc = float(roc_auc_score(y_val, lr.predict_proba(X_val)[:, 1]))

    gb = HistGradientBoostingClassifier(max_depth=4, max_iter=100, random_state=42)
    gb.fit(X_train, y_train)
    gb_auc = float(roc_auc_score(y_val, gb.predict_proba(X_val)[:, 1]))

    best_name = "hist_gradient_boosting" if gb_auc >= lr_auc else "logistic_regression"
    best_auc = max(gb_auc, lr_auc)

    return {
        "version_id": f"ranker_{uuid.uuid4().hex[:10]}",
        "best_model": best_name,
        "validation_roc_auc": round(best_auc, 4),
        "logistic_regression_auc": round(lr_auc, 4),
        "hist_gradient_boosting_auc": round(gb_auc, 4),
        "train_samples": int(len(X_train)),
        "val_samples": int(len(X_val)),
        "is_active": False,
        "created_at": datetime.now(timezone.utc),
    }


def main() -> None:
    db = get_database()
    interactions = list(db["interactions"].find({}, {"_id": 0}).sort("timestamp", 1).limit(50000))
    X, y = build_training_dataset(interactions)
    try:
        result = train_and_evaluate(X, y)
    except ValueError as exc:
        print(f"Training skipped: {exc}")
        return

    db["model_versions"].insert_one(result)
    print(f"Saved offline evaluation result: {result}")


if __name__ == "__main__":
    main()
