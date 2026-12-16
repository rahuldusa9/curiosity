from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from schemas.blocks import ContentBlock, DesignSpec, DifficultyLevel


class GeneratedDiscoverPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1] = 1
    concept: str = Field(min_length=2, max_length=140)
    subject: str = Field(min_length=2, max_length=80)
    difficulty: DifficultyLevel = "intermediate"
    summary_blurb: str = Field(min_length=10, max_length=320)
    design: DesignSpec
    blocks: list[ContentBlock] = Field(min_length=2, max_length=6)
    related_concepts: list[str] = Field(min_length=1, max_length=6)


class DiscoverCard(BaseModel):
    schema_version: Literal[1] = 1
    content_id: str
    concept_id: str
    concept: str
    subject: str
    difficulty: DifficultyLevel
    language: str = "en"
    summary_blurb: str
    design: DesignSpec
    blocks: list[ContentBlock]
    related_concepts: list[str]
    word_count: int
    estimated_read_seconds: int
    generation_model: str
    created_at: datetime


class GeneratedCarouselPage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    page_title: str = Field(min_length=2, max_length=140)
    pedagogical_role: str = Field(min_length=2, max_length=80)
    design: DesignSpec
    blocks: list[ContentBlock] = Field(min_length=2, max_length=10)


class GeneratedCarouselPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1] = 1
    type: Literal["carousel"] = "carousel"
    topic: str = Field(min_length=2, max_length=180)
    subject: str = Field(min_length=2, max_length=80)
    difficulty: DifficultyLevel = "intermediate"
    pages: list[GeneratedCarouselPage] = Field(min_length=10, max_length=10)


class KnowledgePage(BaseModel):
    page_index: int = Field(ge=0, le=9)
    page_title: str
    pedagogical_role: str
    design: DesignSpec
    blocks: list[ContentBlock]
    word_count: int
    estimated_read_seconds: int


class KnowledgeCarousel(BaseModel):
    schema_version: Literal[1] = 1
    type: Literal["carousel"] = "carousel"
    carousel_id: str
    topic: str
    subject: str
    difficulty: DifficultyLevel
    language: str = "en"
    pages: list[KnowledgePage] = Field(min_length=10, max_length=10)
    generation_model: str
    created_at: datetime
