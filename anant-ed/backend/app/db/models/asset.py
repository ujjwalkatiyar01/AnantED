from __future__ import annotations

import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import GUID, JSONX, Base


class LectureAsset(Base):
    __tablename__ = "lecture_assets"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    lecture_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), sa.ForeignKey("lectures.id", ondelete="CASCADE"), nullable=False
    )
    asset_type: Mapped[str] = mapped_column(sa.Text, nullable=False)
    storage_key: Mapped[str] = mapped_column(sa.Text, unique=True, nullable=False)
    original_filename: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    mime_type: Mapped[str] = mapped_column(sa.Text, nullable=False)
    byte_size: Mapped[int] = mapped_column(sa.BigInteger, nullable=False)
    captured_at_ms: Mapped[int | None] = mapped_column(sa.Integer, nullable=True)
    sort_order: Mapped[int] = mapped_column(sa.SmallInteger, nullable=False, default=0)

    ocr_text: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    ocr_confidence: Mapped[float | None] = mapped_column(sa.Float, nullable=True)
    formula_latex: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    formula_confidence: Mapped[float | None] = mapped_column(sa.Float, nullable=True)
    visual_type: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    visual_description: Mapped[str | None] = mapped_column(sa.Text, nullable=True)

    meta: Mapped[dict] = mapped_column("metadata", JSONX(), nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
    )

    __table_args__ = (
        sa.Index("idx_assets_lecture", "lecture_id", "sort_order", "captured_at_ms"),
        sa.Index("idx_assets_type", "lecture_id", "asset_type"),
    )
