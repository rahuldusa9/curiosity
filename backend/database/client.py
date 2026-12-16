from __future__ import annotations

import logging
from typing import Any

from pymongo import MongoClient
from pymongo.database import Database

from config import get_settings

logger = logging.getLogger(__name__)

_mongo_client: MongoClient[dict[str, Any]] | None = None

COLLECTIONS = (
    "users",
    "preferences",
    "concepts",
    "content",
    "carousels",
    "interactions",
    "user_profiles",
    "recommendations",
    "generation_cache",
    "generation_jobs",
    "api_usage",
    "model_versions",
)


def get_mongo_client() -> MongoClient[dict[str, Any]] | None:
    global _mongo_client
    settings = get_settings()
    if not settings.mongodb_uri:
        return None
    if _mongo_client is None:
        _mongo_client = MongoClient(
            settings.mongodb_uri,
            maxPoolSize=10,
            minPoolSize=0,
            serverSelectionTimeoutMS=5000,
            connectTimeoutMS=5000,
            socketTimeoutMS=15000,
            retryWrites=True,
        )
    return _mongo_client


def get_database() -> Database[dict[str, Any]]:
    settings = get_settings()
    client = get_mongo_client()
    if client is None:
        raise RuntimeError("MONGODB_URI is not configured.")
    return client[settings.mongodb_db]


def check_database_health() -> bool:
    try:
        client = get_mongo_client()
        if client is None:
            return False
        client.admin.command("ping")
        return True
    except Exception as exc:
        logger.warning("MongoDB health check failed: %s", exc)
        return False
