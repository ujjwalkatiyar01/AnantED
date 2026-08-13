"""Passwords and tokens.

Passwords: scrypt from the standard library — memory-hard, no native-wheel
install fights on Apple Silicon, constant-time comparison on verify.

JWTs: HS256 via PyJWT. The access token carries `sub` and `role` only — never
email, enrollment, persona or lecture data (06-API-CONTRACT §3). Refresh tokens
carry a `jti` and rotate on every use; the previous jti is revoked. The
revocation set is in-memory, which is a stated single-process boundary
(07-SECURITY) — post-MVP it moves to Redis.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
import time
import uuid

import jwt

from app.core.config import get_settings
from app.core.errors import UnauthenticatedError

_SCRYPT_N, _SCRYPT_R, _SCRYPT_P = 2**14, 8, 1
_ALGO = "HS256"


# --- passwords ---------------------------------------------------------------

def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.scrypt(
        password.encode(), salt=salt, n=_SCRYPT_N, r=_SCRYPT_R, p=_SCRYPT_P
    )
    return "scrypt$" + base64.b64encode(salt).decode() + "$" + base64.b64encode(digest).decode()


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, salt_b64, digest_b64 = stored.split("$")
        if scheme != "scrypt":
            return False
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(digest_b64)
        actual = hashlib.scrypt(
            password.encode(), salt=salt, n=_SCRYPT_N, r=_SCRYPT_R, p=_SCRYPT_P
        )
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


# --- tokens --------------------------------------------------------------------

# jtis of refresh tokens that were rotated or logged out. Single-process.
_revoked_jtis: set[str] = set()


def create_access_token(user_id: str, role: str) -> tuple[str, int]:
    s = get_settings()
    expires_in = s.ACCESS_TOKEN_MINUTES * 60
    now = int(time.time())
    token = jwt.encode(
        {"sub": user_id, "role": role, "type": "access", "iat": now, "exp": now + expires_in},
        s.JWT_SECRET,
        algorithm=_ALGO,
    )
    return token, expires_in


def create_refresh_token(user_id: str, role: str) -> str:
    s = get_settings()
    now = int(time.time())
    return jwt.encode(
        {
            "sub": user_id,
            "role": role,
            "type": "refresh",
            "jti": uuid.uuid4().hex,
            "iat": now,
            "exp": now + s.REFRESH_TOKEN_DAYS * 86400,
        },
        s.JWT_SECRET,
        algorithm=_ALGO,
    )


def decode_token(token: str, *, expected_type: str) -> dict:
    s = get_settings()
    try:
        payload = jwt.decode(token, s.JWT_SECRET, algorithms=[_ALGO])
    except jwt.PyJWTError:
        raise UnauthenticatedError()
    if payload.get("type") != expected_type:
        raise UnauthenticatedError()
    jti = payload.get("jti")
    if jti and jti in _revoked_jtis:
        raise UnauthenticatedError()
    return payload


def revoke_refresh_token(token: str) -> None:
    """Best-effort revocation: an unparseable token is already unusable."""
    try:
        payload = jwt.decode(
            token, get_settings().JWT_SECRET, algorithms=[_ALGO],
            options={"verify_exp": False},
        )
    except jwt.PyJWTError:
        return
    jti = payload.get("jti")
    if jti:
        _revoked_jtis.add(jti)


# --- signed storage URLs -----------------------------------------------------

def sign_blob(storage_key: str, expires_at: int) -> str:
    s = get_settings()
    msg = f"{storage_key}|{expires_at}".encode()
    return hmac.new(s.JWT_SECRET.encode(), msg, hashlib.sha256).hexdigest()


def verify_blob_signature(storage_key: str, expires_at: int, signature: str) -> bool:
    if expires_at < time.time():
        return False
    return hmac.compare_digest(sign_blob(storage_key, expires_at), signature)


def generate_secret() -> str:
    return secrets.token_urlsafe(48)
