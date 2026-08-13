from __future__ import annotations

import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import GUID, Base


class FormulaRecord(Base):
    """One row per protected span per language. verified=false blocks display."""

    __tablename__ = "formula_records"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    lecture_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), sa.ForeignKey("lectures.id", ondelete="CASCADE"), nullable=False
    )
    moment_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), sa.ForeignKey("lecture_moments.id", ondelete="CASCADE"), nullable=False
    )
    language: Mapped[str] = mapped_column(sa.Text, nullable=False)
    token: Mapped[str] = mapped_column(sa.Text, nullable=False)  # <FORMULA_01>
    span_type: Mapped[str] = mapped_column(sa.Text, nullable=False)
    original: Mapped[str] = mapped_column(sa.Text, nullable=False)
    restored: Mapped[str] = mapped_column(sa.Text, nullable=False)
    verified: Mapped[bool] = mapped_column(sa.Boolean, nullable=False)
    checked_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
    )

    __table_args__ = (
        sa.UniqueConstraint("moment_id", "language", "token"),
        sa.Index("idx_formulas_lecture", "lecture_id"),
    )
