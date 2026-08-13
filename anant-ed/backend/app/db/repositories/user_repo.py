from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.user import User


async def by_email(db: AsyncSession, email: str) -> User | None:
    row = await db.execute(select(User).where(User.email == email.lower().strip()))
    return row.scalar_one_or_none()


async def by_id(db: AsyncSession, user_id: str) -> User | None:
    try:
        uid = uuid.UUID(str(user_id))
    except ValueError:
        return None
    return await db.get(User, uid)
