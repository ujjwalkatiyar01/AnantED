"""Seeding routine. Idempotent: running twice changes nothing."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.db.models.enrollment import Enrollment
from app.db.models.user import User
from app.personas.matrix import Band, resolve
from app.seeds.users import CLASS_CODE, STUDENT_PASSWORD, STUDENTS, TEACHER


async def seed_all(db: AsyncSession) -> dict:
    existing = (await db.execute(
        select(User).where(User.email == TEACHER["email"])
    )).scalar_one_or_none()
    if existing:
        return {"seeded": False, "reason": "already seeded"}

    teacher = User(
        email=TEACHER["email"],
        display_name=TEACHER["display_name"],
        role="teacher",
        preferred_language=TEACHER["preferred_language"],
        password_hash=hash_password(TEACHER["password"]),
    )
    db.add(teacher)
    await db.flush()

    for name, email, lang, marks, thinking, comm, parent in STUDENTS:
        student = User(
            email=email,
            display_name=name,
            role="student",
            preferred_language=lang,
            password_hash=hash_password(STUDENT_PASSWORD),
            marks=marks,
            thinking_band=thinking,
            comm_band=comm,
            persona=resolve(marks, Band(thinking)).value,
            parent_name=parent,
        )
        db.add(student)
        await db.flush()
        db.add(Enrollment(
            student_id=student.id, teacher_id=teacher.id,
            class_code=CLASS_CODE, active=True,
        ))
    await db.commit()
    return {"seeded": True, "teacher": TEACHER["email"], "students": len(STUDENTS)}
