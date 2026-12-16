from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import get_settings
from routes import auth, feed, health, interactions, knowledge, metadata, preferences, sessions

settings = get_settings()

app = FastAPI(
    title="Curiosity API",
    version="0.1.0",
    description="Personalized knowledge discovery, dynamic educational generation, and ML recommendation backend.",
    docs_url="/api/docs" if not settings.is_production else None,
    openapi_url="/api/openapi.json" if not settings.is_production else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

app.include_router(health.router)
app.include_router(sessions.router)
app.include_router(auth.router)
app.include_router(feed.router)
app.include_router(knowledge.router)
app.include_router(preferences.router)
app.include_router(interactions.router)
app.include_router(metadata.router)
