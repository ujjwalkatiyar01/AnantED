from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError
from app.db.models.asset import LectureAsset


async def get_in_lecture_or_404(db: AsyncSession, lecture_id, asset_id: str) -> LectureAsset:
    try:
        aid = uuid.UUID(str(asset_id))
    except ValueError:
        raise NotFoundError()
    q = select(LectureAsset).where(
        LectureAsset.id == aid, LectureAsset.lecture_id == lecture_id
    )
    asset = (await db.execute(q)).scalar_one_or_none()
    if asset is None:
        raise NotFoundError()
    return asset


async def count_boards(db: AsyncSession, lecture_id) -> int:
    q = select(func.count(LectureAsset.id)).where(
        LectureAsset.lecture_id == lecture_id,
        LectureAsset.asset_type.in_(["BOARD_FRAME", "BOARD_PHOTO"]),
    )
    return int((await db.execute(q)).scalar_one())


async def list_for_lecture(db: AsyncSession, lecture_id, asset_type: str | None = None):
    q = select(LectureAsset).where(LectureAsset.lecture_id == lecture_id)
    if asset_type:
        q = q.where(LectureAsset.asset_type == asset_type)
    q = q.order_by(LectureAsset.sort_order, LectureAsset.captured_at_ms)
    return list((await db.execute(q)).scalars())
