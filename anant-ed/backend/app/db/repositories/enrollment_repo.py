from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.enrollment import Enrollment
from app.db.models.user import User


async def teacher_owns_class(db: AsyncSession, teacher_id, class_code: str) -> bool:
    row = await db.execute(
        select(Enrollment.id).where(
            Enrollment.teacher_id == teacher_id,
            Enrollment.class_code == class_code,
        ).limit(1)
    )
    return row.first() is not None


async def students_in_class(db: AsyncSession, teacher_id, class_code: str) -> list[User]:
    q = (
        select(User)
        .join(Enrollment, Enrollment.student_id == User.id)
        .where(
            Enrollment.teacher_id == teacher_id,
            Enrollment.class_code == class_code,
            Enrollment.active.is_(True),
        )
        .order_by(User.display_name)
    )
    return list((await db.execute(q)).scalars())
