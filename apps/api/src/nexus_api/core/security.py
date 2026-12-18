"""Password hashing, JWT access tokens, and opaque refresh token helpers."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

import jwt
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher

from nexus_api.core.config import get_settings
from nexus_api.core.exceptions import NexusError

_password_hasher = PasswordHash((Argon2Hasher(),))


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _password_hasher.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against an Argon2id hash."""
    try:
        return _password_hasher.verify(plain_password, password_hash)
    except Exception:
        return False


def create_access_token(user_id: UUID, session_id: UUID) -> tuple[str, int]:
    """Create a short-lived signed JWT access token and return (token, ttl_seconds)."""
    settings = get_settings()
    ttl_seconds = settings.access_token_expire_minutes * 60
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "sid": str(session_id),
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=ttl_seconds)).timestamp()),
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token, ttl_seconds


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT access token, raising NexusError on failure."""
    settings = get_settings()
    try:
        payload: dict[str, Any] = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
    except jwt.ExpiredSignatureError as exc:
        raise NexusError(
            message="Access token has expired.",
            code="TOKEN_EXPIRED",
            status_code=401,
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise NexusError(
            message="Invalid authentication token.",
            code="INVALID_TOKEN",
            status_code=401,
        ) from exc

    if payload.get("type") != "access" or "sub" not in payload or "sid" not in payload:
        raise NexusError(
            message="Malformed authentication token.",
            code="INVALID_TOKEN",
            status_code=401,
        )
    return payload


def generate_refresh_token() -> str:
    """Generate a high-entropy URL-safe refresh token."""
    return secrets.token_urlsafe(48)


def hash_refresh_token(refresh_token: str) -> str:
    """Return deterministic SHA-256 hex digest of a refresh token for DB storage."""
    return hashlib.sha256(refresh_token.encode("utf-8")).hexdigest()
