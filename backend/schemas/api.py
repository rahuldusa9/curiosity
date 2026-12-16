from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from schemas.blocks import DifficultyLevel
from schemas.content import DiscoverCard, KnowledgeCarousel

LengthPreference = Literal["concise", "balanced", "deep"]


class SessionInitRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    initial_interests: list[str] = Field(default_factory=list, max_length=20)
    language: str = Field(default="en", min_length=2, max_length=10)


class UserPreferences(BaseModel):
    explicit_interests: list[str] = Field(default_factory=list, max_length=30)
    excluded_subjects: list[str] = Field(default_factory=list, max_length=30)
    subject_weights: dict[str, float] = Field(default_factory=dict)
    complexity: DifficultyLevel = "intermediate"
    preferred_length: LengthPreference = "balanced"
    language: str = Field(default="en", min_length=2, max_length=10)
    personalization_enabled: bool = True
    onboarding_completed: bool = False


class SessionResponse(BaseModel):
    user_id: str
    is_new: bool
    is_authenticated: bool = False
    email: str | None = None
    display_name: str | None = None
    preferences: UserPreferences


class AuthRegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=5, max_length=160)
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=2, max_length=60)


class AuthLoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=5, max_length=160)
    password: str = Field(min_length=1, max_length=128)


class PreferencesUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    explicit_interests: list[str] | None = Field(default=None, max_length=30)
    excluded_subjects: list[str] | None = Field(default=None, max_length=30)
    subject_weights: dict[str, float] | None = None
    add_interest: str | None = Field(default=None, min_length=2, max_length=60)
    remove_interest: str | None = Field(default=None, min_length=2, max_length=60)
    subject_feedback: tuple[str, Literal["more", "neutral", "less"]] | None = None
    complexity: DifficultyLevel | None = None
    preferred_length: LengthPreference | None = None
    language: str | None = Field(default=None, min_length=2, max_length=10)
    personalization_enabled: bool | None = None
    onboarding_completed: bool | None = None


class FeedResponse(BaseModel):
    items: list[DiscoverCard]
    next_cursor: str | None = None
    has_more: bool = True
    generated_count: int = 0
    reused_count: int = 0


class FeedGenerateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    count: int = Field(default=5, ge=1, le=5)
    exclude_content_ids: list[str] = Field(default_factory=list, max_length=80)
    avoid_headings: list[str] = Field(default_factory=list, max_length=25)


class KnowledgeGenerateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    topic: str = Field(min_length=2, max_length=200)


class KnowledgeListItem(BaseModel):
    carousel_id: str
    topic: str
    subject: str
    difficulty: DifficultyLevel
    created_at: datetime


class KnowledgeListResponse(BaseModel):
    items: list[KnowledgeListItem]


class KnowledgeGenerateResponse(BaseModel):
    carousel: KnowledgeCarousel


class InteractionEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(min_length=8, max_length=80)
    content_id: str = Field(min_length=4, max_length=80)
    concept_id: str = Field(min_length=2, max_length=120)
    subject: str = Field(min_length=2, max_length=80)
    event_type: Literal["impression", "dwell", "quick_skip", "revisit", "scroll_progress"]
    active_ms: int = Field(ge=0, le=3_600_000)
    estimated_read_seconds: int = Field(ge=1, le=1800)
    word_count: int = Field(ge=1, le=5000)
    scroll_depth: float = Field(ge=0.0, le=1.0)
    is_revisit: bool = False
    timestamp: datetime | None = None


class InteractionsBatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    events: list[InteractionEvent] = Field(min_length=1, max_length=50)


class InteractionsBatchResponse(BaseModel):
    accepted: int
    duplicates_ignored: int
    profile_updated: bool


class LearnedTopicSignal(BaseModel):
    topic: str
    score: float
    interaction_count: int
    total_active_seconds: float


class PersonalizationResponse(BaseModel):
    personalization_enabled: bool
    interaction_count: int
    learned_topics: list[LearnedTopicSignal]
    recent_concepts: list[str]
    short_term_active: bool
    long_term_active: bool
    last_updated_at: datetime | None = None


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    database: Literal["connected", "unavailable"]
    openrouter_configured: bool
    environment: str
