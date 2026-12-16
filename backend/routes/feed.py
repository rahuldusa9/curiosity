from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from ai.generation import GenerationService
from ai.openrouter import (
    OpenRouterCreditsError,
    OpenRouterInvalidResponseError,
    OpenRouterNotConfiguredError,
    OpenRouterRateLimitError,
    OpenRouterUnavailableError,
)
from ai.validation import ContentQualityError
from config import get_settings
from database.repositories import CuriosityRepository, get_repository
from schemas.api import FeedGenerateRequest, FeedResponse
from security import enforce_generation_budget, require_session_user, validate_request_origin
from services.preferences_service import PreferencesService
from services.recommender import RecommenderService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["feed"])


def _map_ai_exception(exc: Exception) -> HTTPException:
    if isinstance(exc, OpenRouterNotConfiguredError):
        return HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI content generation service is not configured on this server.",
        )
    if isinstance(exc, OpenRouterCreditsError):
        return HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI provider credits are temporarily unavailable.",
        )
    if isinstance(exc, OpenRouterRateLimitError):
        return HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="AI provider rate limit reached. Please retry in a moment.",
        )
    if isinstance(exc, (OpenRouterUnavailableError, OpenRouterInvalidResponseError, ContentQualityError)):
        logger.warning("AI generation/validation error: %s", exc)
        return HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to generate validated educational content right now. Please retry.",
        )
    logger.exception("Unexpected error in feed/generation endpoint: %s", exc)
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="Unexpected error retrieving feed.",
    )


def get_generation_service(
    repo: CuriosityRepository = Depends(get_repository),
) -> GenerationService:
    return GenerationService(repo=repo)


@router.get("/feed", response_model=FeedResponse)
async def get_feed(
    request: Request,
    limit: int = Query(default=5, ge=1, le=5),
    exclude: str = Query(default="", description="Comma-separated seen content IDs"),
    avoid: str = Query(default="", description="Pipe-separated last 20 headings to avoid"),
    user_id: str = Depends(require_session_user),
    repo: CuriosityRepository = Depends(get_repository),
    gen_service: GenerationService = Depends(get_generation_service),
) -> FeedResponse:
    settings = get_settings()
    pref_service = PreferencesService(repo, settings.embedding_model)
    prefs = (await pref_service.get_or_create(user_id)).model_dump()
    excluded_ids = [x.strip() for x in exclude.split(",") if x.strip()][:80]
    avoid_headings = [h.strip() for h in avoid.split("||") if h.strip()][-20:]

    recommender = RecommenderService(repo=repo, generation=gen_service, settings=settings)

    job_key = await enforce_generation_budget(
        repo=repo,
        user_id=user_id,
        kind="discover_generation",
        max_requests=settings.max_discover_generations_per_window,
        settings=settings,
    )
    try:
        generated_feed = await recommender.get_personalized_feed(
            user_id=user_id,
            preferences=prefs,
            limit=limit,
            exclude_content_ids=excluded_ids,
            avoid_headings=avoid_headings,
        )
    except Exception as exc:
        raise _map_ai_exception(exc) from exc
    finally:
        await repo.release_generation_lock(job_key)

    return generated_feed


@router.post("/feed/generate", response_model=FeedResponse)
async def generate_more_feed(
    request: Request,
    body: FeedGenerateRequest,
    user_id: str = Depends(require_session_user),
    repo: CuriosityRepository = Depends(get_repository),
    gen_service: GenerationService = Depends(get_generation_service),
) -> FeedResponse:
    validate_request_origin(request)
    settings = get_settings()
    pref_service = PreferencesService(repo, settings.embedding_model)
    prefs = (await pref_service.get_or_create(user_id)).model_dump()

    job_key = await enforce_generation_budget(
        repo=repo,
        user_id=user_id,
        kind="discover_generation",
        max_requests=settings.max_discover_generations_per_window,
        settings=settings,
    )
    recommender = RecommenderService(repo=repo, generation=gen_service, settings=settings)
    try:
        return await recommender.get_personalized_feed(
            user_id=user_id,
            preferences=prefs,
            limit=body.count,
            exclude_content_ids=body.exclude_content_ids,
            avoid_headings=body.avoid_headings[-20:],
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise _map_ai_exception(exc) from exc
    finally:
        await repo.release_generation_lock(job_key)
