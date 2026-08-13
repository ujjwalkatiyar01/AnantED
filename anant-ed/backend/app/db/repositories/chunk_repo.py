from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.chunk import KnowledgeChunk


async def for_lecture(
    db: AsyncSession, lecture_id, language: str | None = None
) -> list[KnowledgeChunk]:
    """Always filtered by lecture_id BEFORE anything looks at similarity."""
    q = select(KnowledgeChunk).where(KnowledgeChunk.lecture_id == lecture_id)
    if language:
        q = q.where(KnowledgeChunk.language == language)
    return list((await db.execute(q)).scalars())
