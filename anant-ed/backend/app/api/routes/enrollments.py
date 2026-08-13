"""Class sheet and enrollment management. Teacher-only, always. This is the
one surface where the persona label is visible — to the teacher of that
class, never to students."""

from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import DbDep, TeacherUser
from app.core.audit import write_audit
from app.core.errors import NotFoundError, ValidationApiError
from app.db.models.enrollment import Enrollment
from app.db.repositories import enrollment_repo, user_repo
from app.schemas.persona import EnrollmentRequest

router = APIRouter(prefix="/classes", tags=["enrollments"])


@router.get("/{class_code}/students")
async def class_sheet(class_code: str, db: DbDep, teacher: TeacherUser) -> dict:
    if not await enrollment_repo.teacher_owns_class(db, teacher.id, class_code):
        raise NotFoundError()
    students = await enrollment_repo.students_in_class(db, teacher.id, class_code)
    return {
        "classCode": class_code,
        "items": [
            {
                "id": str(u.id),
                "displayName": u.display_name,
                "preferredLanguage": u.preferred_language,
                "marks": u.marks,
                "thinkingBand": u.thinking_band,
                "commBand": u.comm_band,
                "persona": u.persona,
                "parentName": u.parent_name,
                "assessedAt": u.assessed_at.isoformat() if u.assessed_at else None,
            }
            for u in students
        ],
    }


@router.post("/{class_code}/enrollments", status_code=201)
async def enroll(class_code: str, body: EnrollmentRequest, db: DbDep, teacher: TeacherUser) -> dict:
    if not await enrollment_repo.teacher_owns_class(db, teacher.id, class_code):
        raise NotFoundError()
    student = await user_repo.by_email(db, body.student_email)
    if student is None or student.role != "student":
        raise ValidationApiError("No student account with that email.")
    existing = (await db.execute(
        select(Enrollment).where(
            Enrollment.student_id == student.id, Enrollment.class_code == class_code)
    )).scalar_one_or_none()
    if existing:
        existing.active = True
    else:
        db.add(Enrollment(student_id=student.id, teacher_id=teacher.id,
                          class_code=class_code, active=True))
    await write_audit(db, actor_id=str(teacher.id), actor_role="teacher",
                      action="enrollment.add", target_type="user", target_id=str(student.id))
    await db.commit()
    return {"studentId": str(student.id), "classCode": class_code, "active": True}


@router.delete("/{class_code}/enrollments/{student_id}", status_code=204)
async def unenroll(class_code: str, student_id: str, db: DbDep, teacher: TeacherUser) -> None:
    """Deactivation revokes lecture access immediately; no cached signed URL
    survives beyond its 5-minute expiry."""
    if not await enrollment_repo.teacher_owns_class(db, teacher.id, class_code):
        raise NotFoundError()
    row = (await db.execute(
        select(Enrollment).where(
            Enrollment.student_id == student_id,
            Enrollment.class_code == class_code,
            Enrollment.teacher_id == teacher.id,
        )
    )).scalar_one_or_none()
    if row is None:
        raise NotFoundError()
    row.active = False
    await write_audit(db, actor_id=str(teacher.id), actor_role="teacher",
                      action="enrollment.remove", target_type="user", target_id=student_id)
    await db.commit()
