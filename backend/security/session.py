from __future__ import annotations

import hashlib
import hmac
import secrets
from typing import Optional

from fastapi import Cookie, HTTPException, Request, Response, status

from config import Settings, get_settings

SESSION_COOKIE_NAME = "curiosity_sid"


def _sign_user_id(user_id: str, secret: str) -> str:
    sig = hmac.new(
        secret.encode("utf-8"), user_id.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    return f"{user_id}.{sig}"


def _verify_token(token: str, secret: str) -> Optional[str]:
    if "." not in token:
        return None
    user_id, sig = token.rsplit(".", 1)
    if not user_id.startswith("usr_") or len(user_id) > 64:
        return None
    expected = hmac.new(
        secret.encode("utf-8"), user_id.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    if hmac.compare_digest(sig, expected):
        return user_id
    return None


def issue_session_cookie(response: Response, user_id: str, settings: Settings | None = None) -> None:
    cfg = settings or get_settings()
    token = _sign_user_id(user_id, cfg.session_secret)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=cfg.is_production,
        max_age=60 * 60 * 24 * 90,
        path="/",
    )


def clear_session_cookie(response: Response, settings: Settings | None = None) -> None:
    cfg = settings or get_settings()
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        httponly=True,
        samesite="lax",
        secure=cfg.is_production,
        path="/",
    )


def new_anonymous_user_id() -> str:
    return f"usr_{secrets.token_hex(16)}"


def get_optional_session_user(
    request: Request,
    curiosity_sid: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
) -> Optional[str]:
    raw_token = curiosity_sid or request.cookies.get(SESSION_COOKIE_NAME)
    if not raw_token:
        return None
    settings = get_settings()
    return _verify_token(raw_token, settings.session_secret)


def require_session_user(
    request: Request,
    curiosity_sid: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
) -> str:
    user_id = get_optional_session_user(request, curiosity_sid)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Active Curiosity session required.",
        )
    return user_id
