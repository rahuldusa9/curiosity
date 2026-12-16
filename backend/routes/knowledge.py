from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status

from ai.embeddings import EmbeddingService
from ai.generation import GenerationService
from ai.prompts import sanitize_untrusted_text
from config import get_settings
from database.repositories import CuriosityRepository, get_repository
from ml.user_modelling import SHORT_TERM_ALPHA, adaptive_vector_update
from routes.feed import _map_ai_exception, get_generation_service
from schemas.api import (
    KnowledgeGenerateRequest,
    KnowledgeGenerateResponse,
    KnowledgeListItem,
    KnowledgeListResponse,
)
from schemas.content import KnowledgeCarousel
from security import enforce_generation_budget, require_session_user, validate_request_origin
from services.preferences_service import PreferencesService

router = APIRouter(prefix="/api", tags=["knowledge"])


@router.post("/knowledge/generate", response_model=KnowledgeGenerateResponse)
async def generate_knowledge_carousel(
    request: Request,
    body: KnowledgeGenerateRequest,
    user_id: str = Depends(require_session_user),
    repo: CuriosityRepository = Depends(get_repository),
    gen_service: GenerationService = Depends(get_generation_service),
) -> KnowledgeGenerateResponse:
    validate_request_origin(request)
    settings = get_settings()
    clean_topic = sanitize_untrusted_text(body.topic, max_len=200)
    if len(clean_topic) < 2:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Please enter a meaningful educational topic.",
        )

    pref_service = PreferencesService(repo, settings.embedding_model)
    prefs = await pref_service.get_or_create(user_id)

    job_key = await enforce_generation_budget(
        repo=repo,
        user_id=user_id,
        kind="knowledge_carousel",
        max_requests=settings.max_knowledge_generations_per_window,
        settings=settings,
    )
    try:
        carousel = await gen_service.generate_knowledge_carousel(
            topic=clean_topic,
            user_id=user_id,
            difficulty=prefs.complexity,
            preferred_length=prefs.preferred_length,
            language=prefs.language,
        )
        if prefs.personalization_enabled:
            emb_service = EmbeddingService(repo=repo, settings=settings)
            topic_vec = await emb_service.embed_query(
                f"{carousel.topic} ({carousel.subject})", user_id=user_id
            )
            if topic_vec:
                profile = (await repo.get_user_profile(user_id)) or {}
                updated_short = adaptive_vector_update(
                    profile.get("short_term_vector"),
                    topic_vec,
                    alpha=SHORT_TERM_ALPHA,
                    feedback=0.65,
                )
                await repo.save_user_profile(
                    user_id,
                    {
                        **profile,
                        "embedding_model": settings.embedding_model,
                        "short_term_vector": updated_short,
                    },
                )
        return KnowledgeGenerateResponse(carousel=carousel)
    except HTTPException:
        raise
    except Exception as exc:
        raise _map_ai_exception(exc) from exc
    finally:
        await repo.release_generation_lock(job_key)


@router.get("/knowledge", response_model=KnowledgeListResponse)
async def list_user_carousels(
    user_id: str = Depends(require_session_user),
    repo: CuriosityRepository = Depends(get_repository),
) -> KnowledgeListResponse:
    docs = await repo.list_carousels(user_id=user_id, limit=20)
    items = [KnowledgeListItem.model_validate(d) for d in docs]
    return KnowledgeListResponse(items=items)


@router.get("/knowledge/{carousel_id}", response_model=KnowledgeCarousel)
async def get_knowledge_carousel(
    carousel_id: str,
    user_id: str = Depends(require_session_user),
    repo: CuriosityRepository = Depends(get_repository),
) -> KnowledgeCarousel:
    doc = await repo.get_carousel(carousel_id=carousel_id, user_id=user_id)
    if doc is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carousel not found for this session.",
        )
    return KnowledgeCarousel.model_validate(doc)
