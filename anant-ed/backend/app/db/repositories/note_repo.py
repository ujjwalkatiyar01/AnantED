from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.note import Note


async def get(db: AsyncSession, lecture_id, language: str, persona: str) -> Note | None:
    q = select(Note).where(
        Note.lecture_id == lecture_id,
        Note.language == language,
        Note.persona == persona,
    )
    return (await db.execute(q)).scalar_one_or_none()
