from __future__ import annotations

import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import GUID, JSONX, Base, StrList


class Note(Base):
    __tablename__ = "notes"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    lecture_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), sa.ForeignKey("lectures.id", ondelete="CASCADE"), nullable=False
    )
    language: Mapped[str] = mapped_column(sa.Text, nullable=False)
    persona: Mapped[str] = mapped_column(sa.Text, nullable=False)  # one of nine, or 'neutral'
    overview: Mapped[str] = mapped_column(sa.Text, nullable=False, default="")
    topic_wise_key_points: Mapped[list] = mapped_column(JSONX(), nullable=False, default=list)
    glossary: Mapped[list] = mapped_column(JSONX(), nullable=False, default=list)
    recap: Mapped[str] = mapped_column(sa.Text, nullable=False, default="")
    source_moment_ids: Mapped[list[str]] = mapped_column(StrList(), nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
    )

    __table_args__ = (
        sa.UniqueConstraint("lecture_id", "language", "persona"),
        sa.Index("idx_notes_lookup", "lecture_id", "language", "persona"),
    )
