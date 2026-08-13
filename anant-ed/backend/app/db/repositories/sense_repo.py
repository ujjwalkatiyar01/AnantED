from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.sense_decision import SenseDecision


async def list_for_lecture(db: AsyncSession, lecture_id) -> list[SenseDecision]:
    q = (
        select(SenseDecision)
        .where(SenseDecision.lecture_id == lecture_id)
        .order_by(SenseDecision.term)
    )
    return list((await db.execute(q)).scalars())
