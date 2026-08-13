from __future__ import annotations

import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import GUID, Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(sa.Text, unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(sa.Text, nullable=False)
    role: Mapped[str] = mapped_column(sa.Text, nullable=False)  # teacher | student
    preferred_language: Mapped[str] = mapped_column(sa.Text, nullable=False, default="en")

    password_hash: Mapped[str] = mapped_column(sa.Text, nullable=False, default="")

    # three-axis profile. Teacher-facing only; never rendered to the student.
    marks: Mapped[int | None] = mapped_column(sa.SmallInteger, nullable=True)
    thinking_band: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    comm_band: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    persona: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    assessed_at: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), nullable=True)

    parent_name: Mapped[str | None] = mapped_column(sa.Text, nullable=True)
    auth_subject: Mapped[str | None] = mapped_column(sa.Text, unique=True, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.func.now(),
        onupdate=sa.func.now(), nullable=False,
    )

    __table_args__ = (sa.Index("idx_users_role", "role"),)
