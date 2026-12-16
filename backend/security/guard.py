from __future__ import annotations

import uuid

from fastapi import HTTPException, Request, status

from config import Settings, get_settings
from database.repositories import CuriosityRepository


def validate_request_origin(request: Request, settings: Settings | None = None) -> None:
    """Reject cross-origin mutating/paid requests from untrusted web origins."""
    cfg = settings or get_settings()
    origin = request.headers.get("origin")
    if not origin:
        # Same-origin navigation/server calls or non-browser test clients
        return
    normalized = origin.rstrip("/")
    if normalized in cfg.allowed_origins:
        return
    # Allow preview deployments on same Vercel host if Host header matches origin host
    host = request.headers.get("host", "")
    if host and (normalized == f"https://{host}" or normalized == f"http://{host}"):
        return
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Request origin is not permitted.",
    )


async def enforce_generation_budget(
    *,
    repo: CuriosityRepository,
    user_id: str,
    kind: str,
    max_requests: int,
    settings: Settings | None = None,
) -> str:
    """Durable MongoDB sliding-window rate check + bounded concurrent job lock."""
    cfg = settings or get_settings()
    recent_count = await repo.count_recent_usage(
        user_id=user_id,
        kind=kind,
        window_seconds=cfg.rate_limit_window_seconds,
    )
    if recent_count >= max_requests:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Generation capacity temporarily reached for this window. Please try again shortly.",
        )

    job_key = f"{kind}:{user_id}:{uuid.uuid4().hex[:10]}"
    acquired = await repo.acquire_generation_lock(
        job_key=job_key,
        user_id=user_id,
        kind=kind,
        max_concurrent=cfg.max_concurrent_generations_per_user,
    )
    if not acquired:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Another generation request is already running. Please wait for it to finish.",
        )
    return job_key
