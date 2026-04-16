"""Password hashing and JWT encode/decode helpers.

Uses `bcrypt` directly (passlib is unmaintained). Two separate JWT secrets
so a leaked access secret cannot mint refresh tokens and vice versa.
"""

from datetime import UTC, datetime, timedelta
from typing import Any, Literal

import bcrypt
from jose import JWTError, jwt

from app.config import get_settings

_settings = get_settings()

TokenType = Literal["access", "refresh"]

# bcrypt has a 72-byte password limit. We enforce max 72 chars on the
# Pydantic schema side; truncating here defensively for safety.
_BCRYPT_MAX_BYTES = 72


def _to_bytes(password: str) -> bytes:
    data = password.encode("utf-8")
    return data[:_BCRYPT_MAX_BYTES]


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(_to_bytes(plain), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(_to_bytes(plain), hashed.encode("utf-8"))
    except ValueError:
        return False


def _create_token(subject: str, token_type: TokenType, expires_delta: timedelta) -> str:
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": subject,
        "iat": int(now.timestamp()),
        "exp": int((now + expires_delta).timestamp()),
        "type": token_type,
    }
    secret = _settings.jwt_secret if token_type == "access" else _settings.jwt_refresh_secret
    return jwt.encode(payload, secret, algorithm=_settings.jwt_algorithm)


def create_access_token(user_id: int) -> str:
    return _create_token(
        subject=str(user_id),
        token_type="access",
        expires_delta=timedelta(minutes=_settings.access_token_ttl_minutes),
    )


def create_refresh_token(user_id: int) -> str:
    return _create_token(
        subject=str(user_id),
        token_type="refresh",
        expires_delta=timedelta(days=_settings.refresh_token_ttl_days),
    )


def decode_token(token: str, token_type: TokenType) -> int:
    """Decode a token and return the user id. Raises JWTError on any problem."""
    secret = _settings.jwt_secret if token_type == "access" else _settings.jwt_refresh_secret
    payload = jwt.decode(token, secret, algorithms=[_settings.jwt_algorithm])
    if payload.get("type") != token_type:
        raise JWTError("token type mismatch")
    sub = payload.get("sub")
    if sub is None:
        raise JWTError("missing sub")
    return int(sub)
