"""GET /health — written to diagnose a failing demo in one request. 200 even
when a component is down; the payload reports degradation."""

from __future__ import annotations

import shutil

from fastapi import APIRouter
from sqlalchemy import text

from app.core.config import get_settings
from app.db.session import get_sessionmaker
from app.providers.registry import get_provider
from app.services.embeddings import model_available

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict:
    s = get_settings()
    database = pgvector = False
    try:
        async with get_sessionmaker()() as db:
            await db.execute(text("SELECT 1"))
            database = True
            if db.bind is not None and db.bind.dialect.name == "postgresql":
                row = await db.execute(
                    text("SELECT 1 FROM pg_extension WHERE extname = 'vector'")
                )
                pgvector = row.first() is not None
    except Exception:
        pass

    try:
        provider_health = await get_provider().healthcheck()
    except Exception:
        provider_health = {"ok": False, "models": {}}

    return {
        "status": "ok",
        "ffmpeg": shutil.which(s.FFMPEG_BIN) is not None,
        "database": database,
        "pgvector": pgvector,
        "provider": s.MODEL_PROVIDER,
        "providerOk": provider_health.get("ok", False),
        "models": {**provider_health.get("models", {}), "embeddings": model_available()},
        "version": s.APP_VERSION,
    }
