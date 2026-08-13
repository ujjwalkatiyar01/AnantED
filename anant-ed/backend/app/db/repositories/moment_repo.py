from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError
from app.db.models.moment import LectureMoment
from app.db.models.translation import Translation


async def list_for_lecture(db: AsyncSession, lecture_id) -> list[LectureMoment]:
    q = (
        select(LectureMoment)
        .where(LectureMoment.lecture_id == lecture_id)
        .order_by(LectureMoment.sequence_no)
    )
    return list((await db.execute(q)).scalars())


async def get_in_lecture_or_404(db: AsyncSession, lecture_id, moment_id: str) -> LectureMoment:
    """The lecture_id predicate is part of the query — a moment id from another
    lecture is a 404 even if it exists."""
    try:
        mid = uuid.UUID(str(moment_id))
    except ValueError:
        raise NotFoundError()
    q = select(LectureMoment).where(
        LectureMoment.id == mid, LectureMoment.lecture_id == lecture_id
    )
    moment = (await db.execute(q)).scalar_one_or_none()
    if moment is None:
        raise NotFoundError()
    return moment


async def translations_for(
    db: AsyncSession, moment_ids: list, language: str
) -> dict[str, Translation]:
    if not moment_ids:
        return {}
    q = select(Translation).where(
        Translation.moment_id.in_(moment_ids), Translation.language == language
    )
    return {str(t.moment_id): t for t in (await db.execute(q)).scalars()}
