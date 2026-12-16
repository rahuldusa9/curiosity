from __future__ import annotations

from fastapi import APIRouter

from config import get_settings
from database.client import check_database_health
from schemas.api import HealthResponse

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    settings = get_settings()
    db_ok = check_database_health()
    return HealthResponse(
        status="ok" if db_ok else "degraded",
        database="connected" if db_ok else "unavailable",
        openrouter_configured=bool(settings.groq_api_key.strip()),
        environment=settings.environment,
    )
