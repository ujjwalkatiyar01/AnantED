from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.processing_run import ProcessingRun


async def latest_for_lecture(db: AsyncSession, lecture_id) -> ProcessingRun | None:
    q = (
        select(ProcessingRun)
        .where(ProcessingRun.lecture_id == lecture_id)
        .order_by(ProcessingRun.started_at.desc())
        .limit(1)
    )
    return (await db.execute(q)).scalar_one_or_none()
