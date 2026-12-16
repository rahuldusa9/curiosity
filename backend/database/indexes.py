from __future__ import annotations

import logging
from typing import Any

from pymongo import ASCENDING, DESCENDING
from pymongo.database import Database
from pymongo.operations import SearchIndexModel

from config import get_settings

logger = logging.getLogger(__name__)


def ensure_indexes(db: Database[dict[str, Any]]) -> dict[str, list[str]]:
    """Create standard B-tree/TTL indexes across all 12 Curiosity collections."""
    created: dict[str, list[str]] = {}

    created["users"] = [
        db["users"].create_index([("user_id", ASCENDING)], unique=True, name="idx_user_id"),
        db["users"].create_index([("email_lower", ASCENDING)], unique=True, sparse=True, name="idx_user_email_lower"),
        db["users"].create_index([("last_seen_at", DESCENDING)], name="idx_last_seen"),
    ]
    created["preferences"] = [
        db["preferences"].create_index([("user_id", ASCENDING)], unique=True, name="idx_pref_user_id"),
    ]
    created["concepts"] = [
        db["concepts"].create_index([("concept_id", ASCENDING)], unique=True, name="idx_concept_id"),
        db["concepts"].create_index([("subject", ASCENDING), ("difficulty", ASCENDING)], name="idx_subject_diff"),
        db["concepts"].create_index([("name_lower", ASCENDING)], name="idx_concept_name_lower"),
    ]
    created["content"] = [
        db["content"].create_index([("content_id", ASCENDING)], unique=True, name="idx_content_id"),
        db["content"].create_index([("fingerprint", ASCENDING)], unique=True, name="idx_content_fingerprint"),
        db["content"].create_index(
            [("concept_id", ASCENDING), ("difficulty", ASCENDING), ("language", ASCENDING)],
            name="idx_content_lookup",
        ),
        db["content"].create_index([("owner_user_id", ASCENDING), ("created_at", DESCENDING)], name="idx_owner_created"),
    ]
    created["carousels"] = [
        db["carousels"].create_index([("carousel_id", ASCENDING)], unique=True, name="idx_carousel_id"),
        db["carousels"].create_index([("user_id", ASCENDING), ("created_at", DESCENDING)], name="idx_carousel_user"),
    ]
    created["interactions"] = [
        db["interactions"].create_index([("event_id", ASCENDING)], unique=True, name="idx_event_id"),
        db["interactions"].create_index([("user_id", ASCENDING), ("timestamp", DESCENDING)], name="idx_inter_user_ts"),
        db["interactions"].create_index([("user_id", ASCENDING), ("concept_id", ASCENDING)], name="idx_inter_user_concept"),
        db["interactions"].create_index(
            [("timestamp", ASCENDING)], expireAfterSeconds=60 * 60 * 24 * 180, name="idx_inter_ttl_180d"
        ),
    ]
    created["user_profiles"] = [
        db["user_profiles"].create_index([("user_id", ASCENDING)], unique=True, name="idx_profile_user_id"),
    ]
    created["recommendations"] = [
        db["recommendations"].create_index([("user_id", ASCENDING), ("served_at", DESCENDING)], name="idx_rec_user_served"),
        db["recommendations"].create_index(
            [("served_at", ASCENDING)], expireAfterSeconds=60 * 60 * 24 * 90, name="idx_rec_ttl_90d"
        ),
    ]
    created["generation_cache"] = [
        db["generation_cache"].create_index([("cache_key", ASCENDING)], unique=True, name="idx_cache_key"),
        db["generation_cache"].create_index(
            [("expires_at", ASCENDING)], expireAfterSeconds=0, name="idx_cache_ttl"
        ),
    ]
    created["generation_jobs"] = [
        db["generation_jobs"].create_index([("job_key", ASCENDING)], unique=True, name="idx_job_key"),
        db["generation_jobs"].create_index([("user_id", ASCENDING), ("status", ASCENDING)], name="idx_job_user_status"),
        db["generation_jobs"].create_index(
            [("expires_at", ASCENDING)], expireAfterSeconds=0, name="idx_job_ttl"
        ),
    ]
    created["api_usage"] = [
        db["api_usage"].create_index([("created_at", DESCENDING)], name="idx_usage_ts"),
        db["api_usage"].create_index([("user_id", ASCENDING), ("created_at", DESCENDING)], name="idx_usage_user_ts"),
    ]
    created["model_versions"] = [
        db["model_versions"].create_index([("version_id", ASCENDING)], unique=True, name="idx_model_version_id"),
        db["model_versions"].create_index([("is_active", ASCENDING), ("created_at", DESCENDING)], name="idx_model_active"),
    ]
    return created


def ensure_vector_search_index(db: Database[dict[str, Any]], dimensions: int | None = None) -> str:
    """Create MongoDB Atlas Vector Search index on concepts.embedding."""
    settings = get_settings()
    dims = dimensions or settings.embedding_dimensions
    collection = db["concepts"]

    existing = list(collection.list_search_indexes(name="concepts_vector_index"))
    if existing:
        return "concepts_vector_index (already exists)"

    model = SearchIndexModel(
        definition={
            "fields": [
                {
                    "type": "vector",
                    "path": "embedding",
                    "numDimensions": dims,
                    "similarity": "cosine",
                },
                {"type": "filter", "path": "subject"},
                {"type": "filter", "path": "difficulty"},
                {"type": "filter", "path": "embedding_model"},
            ]
        },
        name="concepts_vector_index",
        type="vectorSearch",
    )
    return collection.create_search_index(model=model)
