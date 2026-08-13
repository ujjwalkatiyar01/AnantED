"""Request dependencies: DB session, current user, role guards.

The JWT carries sub and role only. The user row is loaded fresh on every
request — role, enrollment and persona are never trusted from the client or
from the token beyond routing to the DB lookup.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ForbiddenError, UnauthenticatedError
from app.core.security import decode_token
from app.db.repositories import user_repo
from app.db.session import get_db
from app.db.models.user import User

DbDep = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user(request: Request, db: DbDep) -> User:
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        raise UnauthenticatedError()
    payload = decode_token(auth[7:], expected_type="access")
    user = await user_repo.by_id(db, payload["sub"])
    if user is None:
        raise UnauthenticatedError()
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


async def require_teacher(user: CurrentUser) -> User:
    if user.role != "teacher":
        raise ForbiddenError("Teachers only.")
    return user


async def require_student(user: CurrentUser) -> User:
    if user.role != "student":
        raise ForbiddenError("Students only.")
    return user


TeacherUser = Annotated[User, Depends(require_teacher)]
StudentUser = Annotated[User, Depends(require_student)]
