"""FastAPI dependencies for authentication and request-forgery protection."""

from dataclasses import dataclass
from typing import Optional

from fastapi import Depends, Header, HTTPException, Request, status
from sqlmodel import Session

from backend import config
from backend.database import get_session
from backend.models.database_models import User
from backend.security.tokens import InvalidToken, csrf_token_is_valid, decode_access_token
from backend.services import auth_service


@dataclass
class AuthContext:
    user: User
    session_id: str


def verify_origin(request: Request) -> None:
    """Reject browser requests coming from a website that is not allowed.

    Requests without an Origin header (curl, scripts, tests) are not
    cross-site browser requests and are let through.
    """
    origin = request.headers.get("origin")
    if origin is None:
        return
    own_origin = f"{request.url.scheme}://{request.url.netloc}"
    if origin != own_origin and origin not in config.ALLOWED_ORIGINS:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Request origin is not allowed.")


def get_optional_auth(
    request: Request, db: Session = Depends(get_session)
) -> Optional[AuthContext]:
    token = request.cookies.get(config.AUTH_COOKIE_NAME)
    if not token:
        return None
    try:
        user_id, session_id = decode_access_token(token)
    except InvalidToken:
        return None
    user = auth_service.find_active_user(db, user_id, session_id)
    return AuthContext(user, session_id) if user else None


def get_current_auth(
    auth: Optional[AuthContext] = Depends(get_optional_auth),
) -> AuthContext:
    """Require a valid login."""
    if auth is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated.")
    return auth


def check_csrf(auth: AuthContext, token: Optional[str]) -> None:
    if not token or not csrf_token_is_valid(auth.session_id, token):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "CSRF token is missing or invalid.")


def require_csrf(
    auth: AuthContext = Depends(get_current_auth),
    x_csrf_token: Optional[str] = Header(default=None, alias=config.CSRF_HEADER_NAME),
    _origin: None = Depends(verify_origin),
) -> AuthContext:
    """Require a valid login and CSRF token. Use on every state-changing route."""
    check_csrf(auth, x_csrf_token)
    return auth
