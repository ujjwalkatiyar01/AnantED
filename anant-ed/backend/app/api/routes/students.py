"""Student self-service. The profile view returns the axes and NEVER the
persona label — a student is not told they are a 'Slow Starter'."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter

from app.api.deps import DbDep, StudentUser
from app.personas.assessment import score_assessment
from app.personas.matrix import DEFAULT_PERSONA, Band, resolve
from app.schemas.persona import AssessmentRequest

router = APIRouter(prefix="/students", tags=["students"])


@router.get("/me/profile")
async def my_profile(student: StudentUser) -> dict:
    return {
        "id": str(student.id),
        "displayName": student.display_name,
        "preferredLanguage": student.preferred_language,
        "marks": student.marks,
        "thinkingBand": student.thinking_band,
        "commBand": student.comm_band,
        "assessedAt": student.assessed_at.isoformat() if student.assessed_at else None,
        # persona: deliberately absent
    }


@router.post("/me/assessment")
async def submit_assessment(body: AssessmentRequest, db: DbDep, student: StudentUser) -> dict:
    thinking, comm = score_assessment(body.answers)
    student.thinking_band = thinking.value
    student.comm_band = comm.value
    student.assessed_at = datetime.now(timezone.utc)
    student.persona = (
        resolve(student.marks, Band(thinking)).value
        if student.marks is not None
        else DEFAULT_PERSONA.value
    )
    await db.commit()
    # the response deliberately omits the resolved persona
    return {
        "thinkingBand": thinking.value,
        "commBand": comm.value,
        "updatedAt": student.assessed_at.isoformat(),
    }
