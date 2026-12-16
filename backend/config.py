from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_ROOT_ENV = Path(__file__).resolve().parent.parent / ".env"
if _ROOT_ENV.exists():
    load_dotenv(_ROOT_ENV, override=False)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_ROOT_ENV) if _ROOT_ENV.exists() else None,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: Literal["development", "preview", "production", "test"] = Field(
        default="development", alias="ENVIRONMENT"
    )
    mongodb_uri: str = Field(default="", alias="MONGODB_URI")
    mongodb_db: str = Field(default="curiosity", alias="MONGODB_DB")

    groq_api_key: str = Field(default="", alias="GROQ_API_KEY")
    groq_models: str = Field(
        default="openai/gpt-oss-120b,qwen/qwen3.8-27b", alias="GROQ_MODELS"
    )
    groq_base_url: str = Field(
        default="https://api.groq.com/openai/v1", alias="GROQ_BASE_URL"
    )

    embedding_model: str = "local-charngram-v1"
    embedding_dimensions: int = 256

    session_secret: str = Field(
        default="dev-only-ephemeral-secret-change-in-production-00000000",
        alias="SESSION_SECRET",
    )
    app_origin: str = Field(default="http://localhost:3000", alias="APP_ORIGIN")

    discover_batch_size: int = 5
    max_concurrent_generations_per_user: int = 2
    max_discover_generations_per_window: int = 30
    max_knowledge_generations_per_window: int = 10
    rate_limit_window_seconds: int = 3600

    @property
    def groq_model_list(self) -> list[str]:
        models = [m.strip() for m in self.groq_models.split(",") if m.strip()]
        return models or ["openai/gpt-oss-120b", "qwen/qwen3.8-27b"]

    @property
    def is_production(self) -> bool:
        return self.environment == "production" or bool(os.getenv("VERCEL_ENV") == "production")

    @property
    def allowed_origins(self) -> list[str]:
        origins = [o.strip().rstrip("/") for o in self.app_origin.split(",") if o.strip()]
        vercel_url = os.getenv("VERCEL_URL", "").strip()
        if vercel_url:
            origins.append(f"https://{vercel_url.rstrip('/')}")
        vercel_prod = os.getenv("VERCEL_PROJECT_PRODUCTION_URL", "").strip()
        if vercel_prod:
            origins.append(f"https://{vercel_prod.rstrip('/')}")
        if not self.is_production:
            for dev_origin in ("http://localhost:3000", "http://127.0.0.1:3000"):
                if dev_origin not in origins:
                    origins.append(dev_origin)
        return list(dict.fromkeys(origins))


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
