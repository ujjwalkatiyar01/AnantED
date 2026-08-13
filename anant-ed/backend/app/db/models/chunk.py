from __future__ import annotations

import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import GUID, Base, Embedding, StrList


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    lecture_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), sa.ForeignKey("lectures.id", ondelete="CASCADE"), nullable=False
    )
    moment_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), sa.ForeignKey("lecture_moments.id", ondelete="CASCADE"), nullable=False
    )
    language: Mapped[str] = mapped_column(sa.Text, nullable=False)
    chunk_index: Mapped[int] = mapped_column(sa.SmallInteger, nullable=False)
    content: Mapped[str] = mapped_column(sa.Text, nullable=False)
    start_ms: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    end_ms: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    source_asset_ids: Mapped[list[str]] = mapped_column(StrList(), nullable=False, default=list)
    embedding: Mapped[list] = mapped_column(Embedding(), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
    )

    __table_args__ = (
        sa.UniqueConstraint("moment_id", "language", "chunk_index"),
        # lecture_id leads because every query filters by it first (note 1)
        sa.Index("idx_chunks_lecture", "lecture_id", "language"),
    )
