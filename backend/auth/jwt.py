from __future__ import annotations

import secrets
import hashlib
import hmac
from datetime import datetime, timedelta, timezone
from typing import Any

from jose import JWTError, jwt

from backend.config.security import get_jwt_secret

ALGORITHM = "HS256"
ACCESS_TOKEN_TTL_MINUTES = 15
REFRESH_TOKEN_TTL_DAYS = 7


def _secret() -> str:
    return get_jwt_secret()


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def create_access_token(subject: str, email: str, role: str, ttl_minutes: int = ACCESS_TOKEN_TTL_MINUTES, credential_version: str | None = None) -> str:
    now = _now_utc()
    payload: dict[str, Any] = {
        "sub": subject,
        "email": email,
        "role": role,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=ttl_minutes)).timestamp()),
    }
    if credential_version is not None:
        payload["credential_version"] = credential_version
    return jwt.encode(payload, _secret(), algorithm=ALGORITHM)


def browser_credential_version(user_id: str, password_hash: str) -> str:
    """OAuth consent freshness without exposing password hashes or changing legacy auth."""
    return hmac.new(_secret().encode(), f"oauth-browser:{user_id}:{password_hash}".encode(), hashlib.sha256).hexdigest()


def create_refresh_token(subject: str, email: str, role: str, jti: str | None = None, ttl_days: int = REFRESH_TOKEN_TTL_DAYS) -> str:
    now = _now_utc()
    payload: dict[str, Any] = {
        "sub": subject,
        "email": email,
        "role": role,
        "type": "refresh",
        "jti": jti or secrets.token_hex(16),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(days=ttl_days)).timestamp()),
    }
    return jwt.encode(payload, _secret(), algorithm=ALGORITHM)


def decode_token(token: str) -> dict[str, Any]:
    try:
        return jwt.decode(token, _secret(), algorithms=[ALGORITHM])
    except JWTError as exc:
        raise ValueError("Invalid or expired token") from exc


def refresh_expiry_utc() -> datetime:
    return _now_utc() + timedelta(days=REFRESH_TOKEN_TTL_DAYS)
