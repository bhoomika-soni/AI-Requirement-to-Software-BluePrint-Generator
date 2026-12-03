"""JWT access tokens and CSRF tokens."""

import hashlib
import hmac
from datetime import datetime, timezone
from typing import Tuple

import jwt

from backend import config


class InvalidToken(Exception):
    """The access token is missing, malformed, tampered with or expired."""


def create_access_token(user_id: int, session_id: str, expires_at: datetime) -> str:
    """Create a signed token. *expires_at* is UTC (naive values are treated as UTC)."""
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    payload = {
        "sub": str(user_id),
        "sid": session_id,
        "iat": datetime.now(timezone.utc),
        "exp": expires_at,
    }
    return jwt.encode(payload, config.JWT_SECRET, algorithm=config.JWT_ALGORITHM)


def decode_access_token(token: str) -> Tuple[int, str]:
    """Return ``(user_id, session_id)`` or raise :class:`InvalidToken`."""
    try:
        payload = jwt.decode(
            token,
            config.JWT_SECRET,
            algorithms=[config.JWT_ALGORITHM],
            options={"require": ["sub", "sid", "exp"]},
        )
        return int(payload["sub"]), str(payload["sid"])
    except (jwt.PyJWTError, ValueError, TypeError) as error:
        raise InvalidToken() from error


def create_csrf_token(session_id: str) -> str:
    """A CSRF token tied to one login session and signed with the server secret."""
    return hmac.new(
        config.JWT_SECRET.encode("utf-8"),
        f"csrf:{session_id}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def csrf_token_is_valid(session_id: str, token: str) -> bool:
    return hmac.compare_digest(
        create_csrf_token(session_id).encode("utf-8"), token.encode("utf-8")
    )
