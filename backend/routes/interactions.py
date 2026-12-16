from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request

from ai.embeddings import EmbeddingService
from config import get_settings
from database.repositories import CuriosityRepository, get_repository
from ml.user_modelling import update_profile_from_events
from schemas.api import InteractionsBatchRequest, InteractionsBatchResponse
from security import require_session_user, validate_request_origin
from services.preferences_service import PreferencesService

router = APIRouter(prefix="/api", tags=["interactions"])


@router.post("/interactions", response_model=InteractionsBatchResponse)
async def record_interactions(
    request: Request,
    body: InteractionsBatchRequest,
    user_id: str = Depends(require_session_user),
    repo: CuriosityRepository = Depends(get_repository),
) -> InteractionsBatchResponse:
    validate_request_origin(request)
    settings = get_settings()
    pref_service = PreferencesService(repo, settings.embedding_model)
    prefs = await pref_service.get_or_create(user_id)

    if not prefs.personalization_enabled:
        return InteractionsBatchResponse(
            accepted=0,
            duplicates_ignored=0,
            profile_updated=False,
        )

    now = datetime.now(timezone.utc)
    raw_events = []
    concept_ids: list[str] = []
    for ev in body.events:
        doc = ev.model_dump(mode="python")
        doc["timestamp"] = doc.get("timestamp") or now
        raw_events.append(doc)
        if ev.concept_id not in concept_ids:
            concept_ids.append(ev.concept_id)

    accepted, duplicates = await repo.insert_interactions(user_id, raw_events)
    if accepted == 0:
        return InteractionsBatchResponse(
            accepted=0,
            duplicates_ignored=duplicates,
            profile_updated=False,
        )

    # Fetch concept docs and ensure embeddings exist for adaptive vector updates;
    # for ephemeral Discover cards not persisted to MongoDB, compute query embeddings directly.
    concepts = await repo.find_concepts({"concept_id": {"$in": concept_ids}}, limit=50)
    emb_service = EmbeddingService(repo=repo, settings=settings)
    concept_embeddings = await emb_service.ensure_concept_embeddings(concepts, user_id=user_id)
    for ev in body.events:
        if ev.concept_id not in concept_embeddings:
            vec = await emb_service.embed_query(
                f"{ev.concept_id.replace('_', ' ')} ({ev.subject})", user_id=user_id
            )
            if vec:
                concept_embeddings[ev.concept_id] = vec

    existing_profile = await repo.get_user_profile(user_id)
    updated_profile = update_profile_from_events(
        profile=existing_profile,
        events=raw_events,
        concept_embeddings=concept_embeddings,
        embedding_model=emb_service.active_model_for_vectors(concept_embeddings),
    )
    await repo.save_user_profile(user_id, updated_profile)

    return InteractionsBatchResponse(
        accepted=accepted,
        duplicates_ignored=duplicates,
        profile_updated=True,
    )
