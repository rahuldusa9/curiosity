from __future__ import annotations

import copy
import re
from datetime import datetime, timezone
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from database.repositories import CuriosityRepository, get_repository
from main import app


def _match_query(doc: dict[str, Any], query: dict[str, Any]) -> bool:
    for key, val in query.items():
        if key == "$or":
            if not any(_match_query(doc, clause) for clause in val):
                return False
            continue
        doc_val = doc.get(key)
        if isinstance(val, dict):
            for op, operand in val.items():
                if op == "$in" and doc_val not in operand:
                    return False
                elif op == "$nin" and doc_val in operand:
                    return False
                elif op == "$gt" and not (doc_val is not None and doc_val > operand):
                    return False
                elif op == "$gte" and not (doc_val is not None and doc_val >= operand):
                    return False
                elif op == "$lte" and not (doc_val is not None and doc_val <= operand):
                    return False
                elif op == "$ne" and doc_val == operand:
                    return False
        else:
            if doc_val != val:
                return False
    return True


class _InMemoryCursor:
    def __init__(self, docs: list[dict[str, Any]], projection: dict[str, int] | None):
        self._docs = docs
        self._projection = projection

    def sort(self, field: str, direction: int = 1) -> "_InMemoryCursor":
        self._docs.sort(
            key=lambda d: d.get(field) or datetime.min.replace(tzinfo=timezone.utc),
            reverse=(direction < 0),
        )
        return self

    def limit(self, n: int) -> "_InMemoryCursor":
        self._docs = self._docs[:n]
        return self

    def __iter__(self):
        for d in self._docs:
            yield _apply_projection(d, self._projection)


def _apply_projection(doc: dict[str, Any], projection: dict[str, int] | None) -> dict[str, Any]:
    copied = copy.deepcopy(doc)
    if not projection:
        return copied
    include_keys = [k for k, v in projection.items() if v and k != "_id"]
    if include_keys:
        out = {k: copied[k] for k in include_keys if k in copied}
        if projection.get("_id", 1):
            out["_id"] = copied.get("_id")
        return out
    for k, v in projection.items():
        if v == 0:
            copied.pop(k, None)
    return copied


class InMemoryCollection:
    def __init__(self, unique_fields: tuple[str, ...] = ()):
        self.docs: list[dict[str, Any]] = []
        self.unique_fields = unique_fields

    def _check_unique(self, doc: dict[str, Any], ignore_idx: int | None = None) -> None:
        for field in self.unique_fields:
            if field in doc and doc[field] is not None:
                for idx, existing in enumerate(self.docs):
                    if idx != ignore_idx and existing.get(field) == doc[field]:
                        raise DuplicateKeyError(f"Duplicate key on {field}")

    def find_one(
        self, query: dict[str, Any], projection: dict[str, int] | None = None, sort=None
    ) -> dict[str, Any] | None:
        matches = [d for d in self.docs if _match_query(d, query)]
        if sort:
            field, direction = sort[0]
            matches.sort(
                key=lambda d: d.get(field) or datetime.min.replace(tzinfo=timezone.utc),
                reverse=(direction < 0),
            )
        if not matches:
            return None
        return _apply_projection(matches[0], projection)

    def find(
        self, query: dict[str, Any], projection: dict[str, int] | None = None
    ) -> _InMemoryCursor:
        matches = [d for d in self.docs if _match_query(d, query)]
        return _InMemoryCursor(matches, projection)

    def insert_one(self, doc: dict[str, Any]) -> None:
        copied = copy.deepcopy(doc)
        self._check_unique(copied)
        self.docs.append(copied)

    def replace_one(self, query: dict[str, Any], doc: dict[str, Any], upsert: bool = False) -> None:
        for idx, existing in enumerate(self.docs):
            if _match_query(existing, query):
                self.docs[idx] = copy.deepcopy(doc)
                return
        if upsert:
            self.insert_one(doc)

    def find_one_and_update(
        self,
        query: dict[str, Any],
        update: dict[str, Any],
        upsert: bool = False,
        return_document: ReturnDocument = ReturnDocument.AFTER,
        projection: dict[str, int] | None = None,
    ) -> dict[str, Any] | None:
        target_idx = None
        for idx, d in enumerate(self.docs):
            if _match_query(d, query):
                target_idx = idx
                break

        if target_idx is None:
            if not upsert:
                return None
            new_doc: dict[str, Any] = {}
            for k, v in (update.get("$setOnInsert") or {}).items():
                new_doc[k] = copy.deepcopy(v)
            for k, v in (update.get("$set") or {}).items():
                new_doc[k] = copy.deepcopy(v)
            self._check_unique(new_doc)
            self.docs.append(new_doc)
            return _apply_projection(new_doc, projection)

        old_doc = copy.deepcopy(self.docs[target_idx])
        updated = copy.deepcopy(old_doc)
        set_fields = update.get("$set") or {}
        set_on_insert = update.get("$setOnInsert") or {}
        overlap = set(set_fields.keys()) & set(set_on_insert.keys())
        if overlap:
            from pymongo.errors import OperationFailure

            raise OperationFailure(f"Updating the path '{next(iter(overlap))}' would create a conflict")
        for k, v in set_fields.items():
            updated[k] = copy.deepcopy(v)
        self._check_unique(updated, ignore_idx=target_idx)
        self.docs[target_idx] = updated
        chosen = updated if return_document == ReturnDocument.AFTER else old_doc
        return _apply_projection(chosen, projection)

    def delete_one(self, query: dict[str, Any]) -> None:
        for idx, d in enumerate(self.docs):
            if _match_query(d, query):
                self.docs.pop(idx)
                return

    def delete_many(self, query: dict[str, Any]) -> None:
        self.docs = [d for d in self.docs if not _match_query(d, query)]

    def count_documents(self, query: dict[str, Any]) -> int:
        return sum(1 for d in self.docs if _match_query(d, query))

    def aggregate(self, pipeline: list[dict[str, Any]]) -> list[dict[str, Any]]:
        raise RuntimeError("Vector search aggregation not supported in unit test double")


class InMemoryDatabase:
    def __init__(self) -> None:
        self.collections: dict[str, InMemoryCollection] = {
            "users": InMemoryCollection(("user_id", "email_lower")),
            "preferences": InMemoryCollection(("user_id",)),
            "concepts": InMemoryCollection(("concept_id",)),
            "content": InMemoryCollection(("content_id", "fingerprint")),
            "carousels": InMemoryCollection(("carousel_id",)),
            "interactions": InMemoryCollection(("event_id",)),
            "user_profiles": InMemoryCollection(("user_id",)),
            "recommendations": InMemoryCollection(),
            "generation_cache": InMemoryCollection(("cache_key",)),
            "generation_jobs": InMemoryCollection(("job_key",)),
            "api_usage": InMemoryCollection(),
            "model_versions": InMemoryCollection(("version_id",)),
        }

    def __getitem__(self, name: str) -> InMemoryCollection:
        return self.collections[name]


@pytest.fixture()
def test_repo() -> CuriosityRepository:
    db = InMemoryDatabase()
    return CuriosityRepository(db)  # type: ignore[arg-type]


@pytest.fixture()
def client(test_repo: CuriosityRepository):
    app.dependency_overrides[get_repository] = lambda: test_repo
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
