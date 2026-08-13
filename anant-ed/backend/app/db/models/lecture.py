from __future__ import annotations

import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import GUID, Base, StrList


class Lecture(Base):
    """No approval state exists on this table. `published_at` is written by
    the pipeline (early at reconcile, terminally at verify_publish), never by
    a human. See 03-DATA-MODEL note 3."""

    __tablename__ = "lectures"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    teacher_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    class_code: Mapped[str] = mapped_column(sa.Text, nullable=False)
    title: Mapped[str] = mapped_column(sa.Text, nullable=False)

    input_door: Mapped[str] = mapped_column(sa.Text, nullable=False)
    source_language: Mapped[str] = mapped_column(sa.Text, nullable=False, default="en")
    target_languages: Mapped[list[str]] = mapped_column(StrList(), nullable=False, default=list)
    duration_ms: Mapped[int | None] = mapped_column(sa.Integer, nullable=True)

    processing_status: Mapped[str] = mapped_column(sa.Text, nullable=False, default="UPLOADED")

    has_board: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=False)
    has_visuals: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=False)
    has_timestamps: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=False)

    published_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(),
        onupdate=sa.func.now(), nullable=False,
    )

    __table_args__ = (
        sa.Index("idx_lectures_teacher", "teacher_id", "updated_at"),
        sa.Index("idx_lectures_class", "class_code", "published_at"),
        sa.Index("idx_lectures_status", "processing_status"),
    )
