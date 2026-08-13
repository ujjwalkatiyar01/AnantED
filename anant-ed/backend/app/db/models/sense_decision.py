from __future__ import annotations

import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import GUID, JSONX, Base


class SenseDecision(Base):
    """One row per ambiguous term per lecture. The UNIQUE constraint is what
    "locked lecture-wide" means in practice: a term cannot resolve two ways."""

    __tablename__ = "sense_decisions"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    lecture_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), sa.ForeignKey("lectures.id", ondelete="CASCADE"), nullable=False
    )
    term: Mapped[str] = mapped_column(sa.Text, nullable=False)
    chosen_sense: Mapped[str] = mapped_column(sa.Text, nullable=False)
    keep_source_term: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=True)
    rejected: Mapped[list] = mapped_column(JSONX(), nullable=False, default=list)
    evidence: Mapped[str] = mapped_column(sa.Text, nullable=False)
    evidence_asset_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), sa.ForeignKey("lecture_assets.id", ondelete="SET NULL"), nullable=True
    )
    evidence_moment_id: Mapped[uuid.UUID | None] = mapped_column(
        GUID(), sa.ForeignKey("lecture_moments.id", ondelete="SET NULL"), nullable=True
    )
    confidence: Mapped[float] = mapped_column(sa.Float, nullable=False)
    resolved: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
    )

    __table_args__ = (
        sa.UniqueConstraint("lecture_id", "term"),
        sa.Index("idx_senses_lecture", "lecture_id"),
    )
