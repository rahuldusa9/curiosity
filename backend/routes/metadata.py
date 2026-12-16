from __future__ import annotations

from fastapi import APIRouter

from ml.concepts_seed import AVAILABLE_SUBJECTS

router = APIRouter(prefix="/api", tags=["metadata"])


@router.get("/subjects")
async def list_available_subjects() -> dict[str, list[str]]:
    return {"subjects": AVAILABLE_SUBJECTS}
