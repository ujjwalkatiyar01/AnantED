from __future__ import annotations

import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import GUID, Base, StrList


class LectureMoment(Base):
    """The unit everything else cites."""

    __tablename__ = "lecture_moments"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    lecture_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), sa.ForeignKey("lectures.id", ondelete="CASCADE"), nullable=False
    )
    sequence_no: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    start_ms: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    end_ms: Mapped[int] = mapped_column(sa.Integer, nullable=False)

    original_transcript: Mapped[str] = mapped_column(sa.Text, nullable=False, default="")
    ocr_text: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    formula_latex: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    topic_label: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    key_takeaway: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    asset_ids: Mapped[list[str]] = mapped_column(StrList(), nullable=False, default=list)

    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(),
        onupdate=sa.func.now(), nullable=False,
    )

    __table_args__ = (
        sa.UniqueConstraint("lecture_id", "sequence_no"),
        sa.CheckConstraint(
            "end_ms - start_ms BETWEEN 20000 AND 60000",
            name="moment_duration_20_to_60s",
        ),
        sa.Index("idx_moments_lecture_time", "lecture_id", "start_ms"),
    )
