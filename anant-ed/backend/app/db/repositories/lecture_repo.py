from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError
from app.db.models.enrollment import Enrollment
from app.db.models.lecture import Lecture
from app.db.models.moment import LectureMoment
from app.db.models.user import User


async def get_or_404(db: AsyncSession, lecture_id: str) -> Lecture:
    try:
        lid = uuid.UUID(str(lecture_id))
    except ValueError:
        raise NotFoundError()
    lecture = await db.get(Lecture, lid)
    if lecture is None:
        raise NotFoundError()
    return lecture


async def list_for_user(
    db: AsyncSession, user: User, *, status: str | None, limit: int, cursor: str | None
) -> list[Lecture]:
    """Teachers: lectures they own. Students: published lectures of classes
    they are actively enrolled in — the predicate is inside the query."""
    q = select(Lecture)
    if user.role == "teacher":
        q = q.where(Lecture.teacher_id == user.id)
    else:
        q = q.join(
            Enrollment,
            (Enrollment.class_code == Lecture.class_code)
            & (Enrollment.student_id == user.id)
            & (Enrollment.active.is_(True)),
        ).where(Lecture.published_at.is_not(None))
    if status:
        q = q.where(Lecture.processing_status == status)
    if cursor:
        try:
            q = q.where(Lecture.created_at < datetime.fromisoformat(cursor))
        except ValueError:
            pass
    q = q.order_by(Lecture.created_at.desc()).limit(limit)
    return list((await db.execute(q)).scalars())


async def moments_count(db: AsyncSession, lecture_id) -> int:
    row = await db.execute(
        select(func.count(LectureMoment.id)).where(LectureMoment.lecture_id == lecture_id)
    )
    return int(row.scalar_one())


async def publish_partial(db: AsyncSession, lecture_id) -> None:
    """The early publish at reconcile. Sets published_at once, never twice."""
    lecture = await db.get(Lecture, lecture_id)
    if lecture and lecture.published_at is None:
        lecture.processing_status = "PARTIAL"
        lecture.published_at = datetime.now(timezone.utc)
        await db.flush()
