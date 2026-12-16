from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pymongo.errors import DuplicateKeyError

from config import get_settings
from database.repositories import CuriosityRepository, get_repository
from schemas.api import AuthLoginRequest, AuthRegisterRequest, SessionResponse
from security import (
    get_optional_session_user,
    hash_password,
    issue_session_cookie,
    new_anonymous_user_id,
    validate_request_origin,
    verify_password,
)
from services.preferences_service import PreferencesService

router = APIRouter(prefix="/api/auth", tags=["auth"])

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _normalize_email(raw: str) -> str:
    email = raw.strip().lower()
    if not _EMAIL_RE.match(email):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Please enter a valid email address.",
        )
    return email


@router.post("/register", response_model=SessionResponse)
async def register_account(
    request: Request,
    response: Response,
    body: AuthRegisterRequest,
    existing_user_id: str | None = Depends(get_optional_session_user),
    repo: CuriosityRepository = Depends(get_repository),
) -> SessionResponse:
    validate_request_origin(request)
    settings = get_settings()
    email_lower = _normalize_email(body.email)
    display_name = " ".join(body.display_name.strip().split())
    if len(display_name) < 2:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Display name must be at least 2 characters.",
        )

    existing_account = await repo.get_user_by_email(email_lower)
    if existing_account is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists. Please sign in.",
        )

    # Upgrade current anonymous session so the user keeps their trained profile,
    # unless the current session already belongs to another authenticated account.
    target_user_id = new_anonymous_user_id()
    if existing_user_id:
        current_user = await repo.get_user_by_id(existing_user_id)
        if not current_user or not current_user.get("is_authenticated"):
            target_user_id = existing_user_id

    pw_hash = hash_password(body.password)
    try:
        user_doc = await repo.register_user_credentials(
            user_id=target_user_id,
            email=email_lower,
            display_name=display_name,
            password_hash=pw_hash,
        )
    except DuplicateKeyError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists. Please sign in.",
        )

    pref_service = PreferencesService(repo, settings.embedding_model)
    prefs = await pref_service.get_or_create(target_user_id)

    issue_session_cookie(response, target_user_id, settings)
    return SessionResponse(
        user_id=target_user_id,
        is_new=False,
        is_authenticated=True,
        email=user_doc.get("email"),
        display_name=user_doc.get("display_name"),
        preferences=prefs,
    )


@router.post("/login", response_model=SessionResponse)
async def login_account(
    request: Request,
    response: Response,
    body: AuthLoginRequest,
    repo: CuriosityRepository = Depends(get_repository),
) -> SessionResponse:
    validate_request_origin(request)
    settings = get_settings()
    email_lower = _normalize_email(body.email)

    user_doc = await repo.get_user_by_email(email_lower)
    if not user_doc or not user_doc.get("password_hash"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not verify_password(body.password, str(user_doc["password_hash"])):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    user_id = str(user_doc["user_id"])
    await repo.upsert_user(user_id)
    pref_service = PreferencesService(repo, settings.embedding_model)
    prefs = await pref_service.get_or_create(user_id)

    issue_session_cookie(response, user_id, settings)
    return SessionResponse(
        user_id=user_id,
        is_new=False,
        is_authenticated=True,
        email=user_doc.get("email"),
        display_name=user_doc.get("display_name"),
        preferences=prefs,
    )


@router.post("/logout", response_model=SessionResponse)
async def logout_account(
    request: Request,
    response: Response,
    repo: CuriosityRepository = Depends(get_repository),
) -> SessionResponse:
    validate_request_origin(request)
    settings = get_settings()

    fresh_user_id = new_anonymous_user_id()
    await repo.upsert_user(fresh_user_id)
    pref_service = PreferencesService(repo, settings.embedding_model)
    prefs = await pref_service.get_or_create(fresh_user_id)

    issue_session_cookie(response, fresh_user_id, settings)
    return SessionResponse(
        user_id=fresh_user_id,
        is_new=True,
        is_authenticated=False,
        email=None,
        display_name=None,
        preferences=prefs,
    )
