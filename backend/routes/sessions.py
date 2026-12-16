from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response

from config import get_settings
from database.repositories import CuriosityRepository, get_repository
from schemas.api import SessionInitRequest, SessionResponse
from security import (
    get_optional_session_user,
    issue_session_cookie,
    new_anonymous_user_id,
    validate_request_origin,
)
from services.preferences_service import PreferencesService

router = APIRouter(prefix="/api", tags=["sessions"])


@router.post("/session", response_model=SessionResponse)
async def initialize_session(
    request: Request,
    response: Response,
    body: SessionInitRequest | None = None,
    existing_user_id: str | None = Depends(get_optional_session_user),
    repo: CuriosityRepository = Depends(get_repository),
) -> SessionResponse:
    validate_request_origin(request)
    settings = get_settings()

    is_new = existing_user_id is None
    user_id = existing_user_id or new_anonymous_user_id()
    user_doc = await repo.upsert_user(user_id)

    pref_service = PreferencesService(repo, settings.embedding_model)
    prefs = await pref_service.get_or_create(user_id)

    if body and body.initial_interests:
        from schemas.api import PreferencesUpdateRequest

        prefs = await pref_service.update_preferences(
            user_id,
            PreferencesUpdateRequest(
                explicit_interests=body.initial_interests,
                language=body.language,
                onboarding_completed=True,
            ),
        )

    issue_session_cookie(response, user_id, settings)
    return SessionResponse(
        user_id=user_id,
        is_new=is_new,
        is_authenticated=bool(user_doc.get("is_authenticated", False)),
        email=user_doc.get("email"),
        display_name=user_doc.get("display_name"),
        preferences=prefs,
    )
