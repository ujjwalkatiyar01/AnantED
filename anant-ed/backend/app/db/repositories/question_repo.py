from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.question import Question


async def list_for_lecture(db: AsyncSession, lecture_id, limit: int = 100) -> list[Question]:
    """Teacher view. Callers must never join user identity onto these rows —
    the Doubt Bot's anonymity is preserved at the API layer."""
    q = (
        select(Question)
        .where(Question.lecture_id == lecture_id)
        .order_by(Question.created_at.desc())
        .limit(limit)
    )
    return list((await db.execute(q)).scalars())
