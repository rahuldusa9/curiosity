from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from anyio import to_thread
from pymongo import ReturnDocument
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from database.client import get_database


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class CuriosityRepository:
    """Thread-offloaded repository over MongoDB collections."""

    def __init__(self, db: Database[dict[str, Any]]):
        self.db = db

    async def run(self, fn: Any, *args: Any, **kwargs: Any) -> Any:
        return await to_thread.run_sync(lambda: fn(*args, **kwargs))

    # --- Users & Preferences ---
    async def upsert_user(self, user_id: str) -> dict[str, Any]:
        now = utcnow()

        def _op() -> dict[str, Any]:
            doc = self.db["users"].find_one_and_update(
                {"user_id": user_id},
                {
                    "$set": {"last_seen_at": now},
                    "$setOnInsert": {"user_id": user_id, "created_at": now},
                },
                upsert=True,
                return_document=ReturnDocument.AFTER,
                projection={"_id": 0},
            )
            return doc

        return await self.run(_op)

    async def get_user_by_id(self, user_id: str) -> dict[str, Any] | None:
        return await self.run(
            lambda: self.db["users"].find_one({"user_id": user_id}, {"_id": 0})
        )

    async def get_user_by_email(self, email_lower: str) -> dict[str, Any] | None:
        return await self.run(
            lambda: self.db["users"].find_one({"email_lower": email_lower}, {"_id": 0})
        )

    async def register_user_credentials(
        self,
        *,
        user_id: str,
        email: str,
        display_name: str,
        password_hash: str,
    ) -> dict[str, Any]:
        now = utcnow()
        email_lower = email.strip().lower()

        def _op() -> dict[str, Any]:
            return self.db["users"].find_one_and_update(
                {"user_id": user_id},
                {
                    "$set": {
                        "email": email.strip(),
                        "email_lower": email_lower,
                        "display_name": display_name.strip(),
                        "password_hash": password_hash,
                        "is_authenticated": True,
                        "last_seen_at": now,
                    },
                    "$setOnInsert": {"user_id": user_id, "created_at": now},
                },
                upsert=True,
                return_document=ReturnDocument.AFTER,
                projection={"_id": 0},
            )

        return await self.run(_op)

    async def get_preferences(self, user_id: str) -> dict[str, Any] | None:
        return await self.run(
            lambda: self.db["preferences"].find_one({"user_id": user_id}, {"_id": 0})
        )

    async def save_preferences(self, user_id: str, prefs: dict[str, Any]) -> dict[str, Any]:
        now = utcnow()
        clean_prefs = {k: v for k, v in prefs.items() if k not in ("created_at", "_id")}
        payload = {**clean_prefs, "user_id": user_id, "updated_at": now}

        def _op() -> dict[str, Any]:
            return self.db["preferences"].find_one_and_update(
                {"user_id": user_id},
                {"$set": payload, "$setOnInsert": {"created_at": now}},
                upsert=True,
                return_document=ReturnDocument.AFTER,
                projection={"_id": 0},
            )

        return await self.run(_op)

    # --- Concepts ---
    async def get_concept(self, concept_id: str) -> dict[str, Any] | None:
        return await self.run(
            lambda: self.db["concepts"].find_one({"concept_id": concept_id}, {"_id": 0})
        )

    async def find_concepts(
        self,
        filter_query: dict[str, Any] | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        query = filter_query or {}
        return await self.run(
            lambda: list(self.db["concepts"].find(query, {"_id": 0}).limit(limit))
        )

    async def upsert_concept(self, concept_doc: dict[str, Any]) -> dict[str, Any]:
        now = utcnow()
        cid = concept_doc["concept_id"]
        to_set = {k: v for k, v in concept_doc.items() if k != "created_at"}
        to_set["updated_at"] = now

        def _op() -> dict[str, Any]:
            return self.db["concepts"].find_one_and_update(
                {"concept_id": cid},
                {"$set": to_set, "$setOnInsert": {"created_at": now}},
                upsert=True,
                return_document=ReturnDocument.AFTER,
                projection={"_id": 0},
            )

        return await self.run(_op)

    async def vector_search_concepts(
        self,
        query_vector: list[float],
        embedding_model: str,
        excluded_subjects: list[str],
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """Execute Atlas $vectorSearch when supported, otherwise return [] to trigger exact fallback."""
        filter_doc: dict[str, Any] = {"embedding_model": embedding_model}
        if excluded_subjects:
            filter_doc["subject"] = {"$nin": excluded_subjects}

        pipeline = [
            {
                "$vectorSearch": {
                    "index": "concepts_vector_index",
                    "path": "embedding",
                    "queryVector": query_vector,
                    "numCandidates": max(limit * 8, 60),
                    "limit": limit,
                    "filter": filter_doc,
                }
            },
            {
                "$project": {
                    "_id": 0,
                    "concept_id": 1,
                    "name": 1,
                    "subject": 1,
                    "description": 1,
                    "related_concepts": 1,
                    "difficulty": 1,
                    "embedding": 1,
                    "embedding_model": 1,
                    "embedding_dims": 1,
                    "vector_score": {"$meta": "vectorSearchScore"},
                }
            },
        ]

        def _op() -> list[dict[str, Any]]:
            try:
                return list(self.db["concepts"].aggregate(pipeline))
            except Exception:
                return []

        return await self.run(_op)

    # --- Carousels ---
    async def save_carousel(self, carousel_doc: dict[str, Any]) -> dict[str, Any]:
        await self.run(lambda: self.db["carousels"].insert_one({**carousel_doc}))
        return {k: v for k, v in carousel_doc.items() if k != "_id"}

    async def get_carousel(self, carousel_id: str, user_id: str) -> dict[str, Any] | None:
        return await self.run(
            lambda: self.db["carousels"].find_one(
                {"carousel_id": carousel_id, "user_id": user_id}, {"_id": 0}
            )
        )

    async def list_carousels(self, user_id: str, limit: int = 20) -> list[dict[str, Any]]:
        return await self.run(
            lambda: list(
                self.db["carousels"]
                .find(
                    {"user_id": user_id},
                    {
                        "_id": 0,
                        "carousel_id": 1,
                        "topic": 1,
                        "subject": 1,
                        "difficulty": 1,
                        "created_at": 1,
                    },
                )
                .sort("created_at", -1)
                .limit(limit)
            )
        )

    # --- Interactions & Profiles ---
    async def insert_interactions(
        self, user_id: str, events: list[dict[str, Any]]
    ) -> tuple[int, int]:
        accepted = 0
        duplicates = 0

        def _op() -> tuple[int, int]:
            nonlocal accepted, duplicates
            for ev in events:
                doc = {**ev, "user_id": user_id}
                try:
                    self.db["interactions"].insert_one(doc)
                    accepted += 1
                except DuplicateKeyError:
                    duplicates += 1
            return accepted, duplicates

        return await self.run(_op)

    async def count_interactions(self, user_id: str) -> int:
        return await self.run(
            lambda: self.db["interactions"].count_documents({"user_id": user_id})
        )

    async def get_user_profile(self, user_id: str) -> dict[str, Any] | None:
        return await self.run(
            lambda: self.db["user_profiles"].find_one({"user_id": user_id}, {"_id": 0})
        )

    async def save_user_profile(self, user_id: str, profile: dict[str, Any]) -> dict[str, Any]:
        now = utcnow()
        clean_profile = {k: v for k, v in profile.items() if k not in ("created_at", "_id")}
        payload = {**clean_profile, "user_id": user_id, "updated_at": now}

        def _op() -> dict[str, Any]:
            return self.db["user_profiles"].find_one_and_update(
                {"user_id": user_id},
                {"$set": payload, "$setOnInsert": {"created_at": now}},
                upsert=True,
                return_document=ReturnDocument.AFTER,
                projection={"_id": 0},
            )

        return await self.run(_op)

    async def append_recent_headings(
        self, user_id: str, headings: list[str], keep: int = 20
    ) -> list[str]:
        """Persist only the last `keep` (20) Discover headings on the user profile for anti-repetition."""
        now = utcnow()
        clean_new = [" ".join(h.strip().split())[:150] for h in headings if h.strip()]

        def _op() -> list[str]:
            existing = self.db["user_profiles"].find_one({"user_id": user_id}, {"recent_headings": 1})
            current: list[str] = list((existing or {}).get("recent_headings") or [])
            seen_lower = {x.lower() for x in current}
            for h in clean_new:
                if h.lower() not in seen_lower:
                    current.append(h)
                    seen_lower.add(h.lower())
            trimmed = current[-keep:]
            self.db["user_profiles"].find_one_and_update(
                {"user_id": user_id},
                {
                    "$set": {"recent_headings": trimmed, "updated_at": now},
                    "$setOnInsert": {"user_id": user_id, "created_at": now},
                },
                upsert=True,
            )
            return trimmed

        return await self.run(_op)

    async def reset_user_profile(self, user_id: str) -> None:
        await self.run(lambda: self.db["user_profiles"].delete_one({"user_id": user_id}))

    async def delete_all_user_data(self, user_id: str) -> None:
        def _op() -> None:
            for col in (
                "users",
                "preferences",
                "interactions",
                "user_profiles",
                "recommendations",
                "carousels",
                "generation_jobs",
            ):
                self.db[col].delete_many({"user_id": user_id})
            self.db["content"].delete_many({"owner_user_id": user_id, "reusable": False})

        await self.run(_op)

    # --- Recommendations, Cache, Jobs, Usage ---
    async def log_recommendations(self, record: dict[str, Any]) -> None:
        await self.run(lambda: self.db["recommendations"].insert_one({**record}))

    async def get_cached_generation(self, cache_key: str) -> dict[str, Any] | None:
        now = utcnow()
        return await self.run(
            lambda: self.db["generation_cache"].find_one(
                {"cache_key": cache_key, "expires_at": {"$gt": now}}, {"_id": 0}
            )
        )

    async def set_cached_generation(
        self, cache_key: str, value: dict[str, Any], ttl_seconds: int = 86400
    ) -> None:
        now = utcnow()
        doc = {
            "cache_key": cache_key,
            "value": value,
            "created_at": now,
            "expires_at": now + timedelta(seconds=ttl_seconds),
        }
        await self.run(
            lambda: self.db["generation_cache"].replace_one(
                {"cache_key": cache_key}, doc, upsert=True
            )
        )

    async def acquire_generation_lock(
        self, job_key: str, user_id: str, kind: str, max_concurrent: int, ttl_seconds: int = 90
    ) -> bool:
        now = utcnow()
        expires = now + timedelta(seconds=ttl_seconds)

        def _op() -> bool:
            self.db["generation_jobs"].delete_many({"expires_at": {"$lte": now}})
            active_for_user = self.db["generation_jobs"].count_documents(
                {"user_id": user_id, "kind": kind, "status": "running", "expires_at": {"$gt": now}}
            )
            if active_for_user >= max_concurrent:
                return False
            try:
                self.db["generation_jobs"].insert_one(
                    {
                        "job_key": job_key,
                        "user_id": user_id,
                        "kind": kind,
                        "status": "running",
                        "created_at": now,
                        "expires_at": expires,
                    }
                )
                return True
            except DuplicateKeyError:
                return False

        return await self.run(_op)

    async def release_generation_lock(self, job_key: str) -> None:
        await self.run(lambda: self.db["generation_jobs"].delete_one({"job_key": job_key}))

    async def count_recent_usage(self, user_id: str, kind: str, window_seconds: int) -> int:
        cutoff = utcnow() - timedelta(seconds=window_seconds)
        return await self.run(
            lambda: self.db["api_usage"].count_documents(
                {"user_id": user_id, "kind": kind, "created_at": {"$gte": cutoff}}
            )
        )

    async def log_api_usage(self, record: dict[str, Any]) -> None:
        doc = {**record, "created_at": utcnow()}
        await self.run(lambda: self.db["api_usage"].insert_one(doc))

    async def get_active_model_version(self) -> dict[str, Any] | None:
        return await self.run(
            lambda: self.db["model_versions"].find_one(
                {"is_active": True}, {"_id": 0}, sort=[("created_at", -1)]
            )
        )


def get_repository() -> CuriosityRepository:
    return CuriosityRepository(get_database())
