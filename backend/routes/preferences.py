from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response

from config import get_settings
from database.repositories import CuriosityRepository, get_repository
from schemas.api import (
    LearnedTopicSignal,
    PersonalizationResponse,
    PreferencesUpdateRequest,
    UserPreferences,
)
from security import clear_session_cookie, require_session_user, validate_request_origin
from services.preferences_service import PreferencesService

router = APIRouter(prefix="/api", tags=["preferences"])


@router.get("/preferences", response_model=UserPreferences)
async def get_preferences(
    user_id: str = Depends(require_session_user),
    repo: CuriosityRepository = Depends(get_repository),
) -> UserPreferences:
    settings = get_settings()
    service = PreferencesService(repo, settings.embedding_model)
    return await service.get_or_create(user_id)


@router.patch("/preferences", response_model=UserPreferences)
async def update_preferences(
    request: Request,
    body: PreferencesUpdateRequest,
    user_id: str = Depends(require_session_user),
    repo: CuriosityRepository = Depends(get_repository),
) -> UserPreferences:
    validate_request_origin(request)
    settings = get_settings()
    service = PreferencesService(repo, settings.embedding_model)
    return await service.update_preferences(user_id, body)


@router.get("/personalization", response_model=PersonalizationResponse)
async def get_personalization_summary(
    user_id: str = Depends(require_session_user),
    repo: CuriosityRepository = Depends(get_repository),
) -> PersonalizationResponse:
    settings = get_settings()
    pref_service = PreferencesService(repo, settings.embedding_model)
    prefs = await pref_service.get_or_create(user_id)
    profile = (await repo.get_user_profile(user_id)) or {}

    topic_stats = profile.get("topic_stats") or {}
    learned = [
        LearnedTopicSignal(
            topic=topic,
            score=round(float(stat.get("score", 0.0)), 3),
            interaction_count=int(stat.get("interaction_count", 0)),
            total_active_seconds=round(float(stat.get("total_active_seconds", 0.0)), 1),
        )
        for topic, stat in topic_stats.items()
        if int(stat.get("interaction_count", 0)) > 0
    ]
    learned.sort(key=lambda item: (item.score, item.interaction_count), reverse=True)

    return PersonalizationResponse(
        personalization_enabled=prefs.personalization_enabled,
        interaction_count=int(profile.get("interaction_count", 0)),
        learned_topics=learned,
        recent_concepts=list(profile.get("recent_concepts", [])[-10:]),
        short_term_active=bool(profile.get("short_term_vector")),
        long_term_active=bool(profile.get("long_term_vector")),
        last_updated_at=profile.get("last_interaction_at"),
    )


@router.post("/personalization/reset")
async def reset_learned_personalization(
    request: Request,
    user_id: str = Depends(require_session_user),
    repo: CuriosityRepository = Depends(get_repository),
) -> dict[str, str]:
    validate_request_origin(request)
    await repo.reset_user_profile(user_id)
    return {"status": "learned_profile_reset"}


@router.delete("/user/data")
async def delete_user_data(
    request: Request,
    response: Response,
    user_id: str = Depends(require_session_user),
    repo: CuriosityRepository = Depends(get_repository),
) -> dict[str, str]:
    validate_request_origin(request)
    await repo.delete_all_user_data(user_id)
    clear_session_cookie(response)
    return {"status": "user_data_deleted"}
