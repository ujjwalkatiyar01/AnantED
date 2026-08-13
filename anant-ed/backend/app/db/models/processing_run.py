from __future__ import annotations

import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import GUID, JSONX, Base


class ProcessingRun(Base):
    __tablename__ = "processing_runs"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    lecture_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), sa.ForeignKey("lectures.id", ondelete="CASCADE"), nullable=False
    )
    door: Mapped[str] = mapped_column(sa.Text, nullable=False)
    provider: Mapped[str] = mapped_column(sa.Text, nullable=False)
    current_stage: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    # { "transcribe": {"state":"done","ms":112000},
    #   "read_board": {"state":"running","done":14,"total":19} }
    stage_states: Mapped[dict] = mapped_column(JSONX(), nullable=False, default=dict)
    started_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
    )
    finished_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)
    resumed_count: Mapped[int] = mapped_column(sa.SmallInteger, nullable=False, default=0)
    error: Mapped[dict] = mapped_column(JSONX(), nullable=False, default=dict)

    __table_args__ = (sa.Index("idx_runs_lecture", "lecture_id", "started_at"),)
