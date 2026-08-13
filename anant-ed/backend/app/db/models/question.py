from __future__ import annotations

import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import GUID, Base, StrList


class Question(Base):
    __tablename__ = "questions"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    lecture_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), sa.ForeignKey("lectures.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    language: Mapped[str] = mapped_column(sa.Text, nullable=False)
    intent: Mapped[str] = mapped_column(sa.Text, nullable=False)
    question_text: Mapped[str] = mapped_column(sa.Text, nullable=False)
    answer_text: Mapped[str] = mapped_column(sa.Text, nullable=False, default="")
    grounded: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=False)
    refusal_reason: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    cited_moment_ids: Mapped[list[str]] = mapped_column(StrList(), nullable=False, default=list)
    persona_applied: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    provider: Mapped[str] = mapped_column(sa.Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
    )

    __table_args__ = (
        sa.Index("idx_questions_lecture", "lecture_id", "created_at"),
        sa.Index("idx_questions_user", "user_id", "created_at"),
    )
