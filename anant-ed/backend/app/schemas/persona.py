from __future__ import annotations

from pydantic import Field

from app.schemas.common import CamelModel


class AssessmentRequest(CamelModel):
    answers: list[int] = Field(min_length=8, max_length=8)


class EnrollmentRequest(CamelModel):
    student_email: str
