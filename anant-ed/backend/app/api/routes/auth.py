"""Auth routes. Access 15 min, refresh 7 days, rotation on refresh.

/auth/me strips persona, marks and bands for students — those exist to shape
notes server-side and never reach the student's browser.
"""

from __future__ import annotations

from fastapi import APIRouter, Request

from app.api.deps import CurrentUser, DbDep
from app.core.config import get_settings
from app.core.errors import UnauthenticatedError
from app.core.rate_limit import check_login
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    revoke_refresh_token,
    verify_password,
)
from app.db.repositories import user_repo
from app.schemas.auth import LoginRequest, LogoutRequest, RefreshRequest

router = APIRouter(prefix="/auth", tags=["auth"])


def _public_user(user, *, include_profile: bool) -> dict:
    out = {
        "id": str(user.id),
        "displayName": user.display_name,
        "role": user.role,
        "preferredLanguage": user.preferred_language,
    }
    if include_profile:  # teachers see profile axes; students never do here
        out.update({
            "marks": user.marks,
            "thinkingBand": user.thinking_band,
            "commBand": user.comm_band,
        })
    return out


@router.post("/login")
async def login(body: LoginRequest, request: Request, db: DbDep) -> dict:
    check_login(request.client.host if request.client else "?",
                get_settings().LOGIN_PER_MINUTE)
    user = await user_repo.by_email(db, body.email)
    # same error for wrong email and wrong password: no account enumeration
    if user is None or not verify_password(body.password, user.password_hash):
        raise UnauthenticatedError("Invalid email or password.")
    access, expires_in = create_access_token(str(user.id), user.role)
    return {
        "accessToken": access,
        "refreshToken": create_refresh_token(str(user.id), user.role),
        "expiresIn": expires_in,
        "user": _public_user(user, include_profile=False),
    }


@router.post("/refresh")
async def refresh(body: RefreshRequest, db: DbDep) -> dict:
    payload = decode_token(body.refresh_token, expected_type="refresh")
    user = await user_repo.by_id(db, payload["sub"])
    if user is None:
        raise UnauthenticatedError()
    revoke_refresh_token(body.refresh_token)  # rotation: old token dies now
    access, expires_in = create_access_token(str(user.id), user.role)
    return {
        "accessToken": access,
        "refreshToken": create_refresh_token(str(user.id), user.role),
        "expiresIn": expires_in,
    }


@router.post("/logout")
async def logout(body: LogoutRequest) -> dict:
    if body.refresh_token:
        revoke_refresh_token(body.refresh_token)
    return {"ok": True}


@router.get("/me")
async def me(user: CurrentUser) -> dict:
    return _public_user(user, include_profile=user.role == "teacher")
