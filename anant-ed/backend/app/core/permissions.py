"""The one authorization gate.

Every route taking a lectureId calls authorize_lecture_access before reading
data, queuing work, signing a URL or invoking a model. Teacher access is
ownership. Student access is an active enrollment row matching the lecture's
class_code — the predicate runs as a query, and client-supplied claims are
never consulted.

Denial is NotFoundError (404), never 403: 403 confirms the lecture exists.
"""

from __future__ import annotations

from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError
from app.db.models.enrollment import Enrollment
from app.db.models.lecture import Lecture
from app.db.models.user import User

Action = Literal["view", "ask", "manage"]


async def authorize_lecture_access(
    db: AsyncSession, user: User, lecture: Lecture, action: Action
) -> None:
    if user.role == "teacher":
        if str(lecture.teacher_id) == str(user.id):
            return
        raise NotFoundError()

    # students never manage
    if action == "manage":
        raise NotFoundError()

    # students only see lectures that have published (PARTIAL counts)
    if lecture.published_at is None:
        raise NotFoundError()

    row = await db.execute(
        select(Enrollment.id).where(
            Enrollment.student_id == user.id,
            Enrollment.class_code == lecture.class_code,
            Enrollment.active.is_(True),
        )
    )
    if row.first() is None:
        raise NotFoundError()
