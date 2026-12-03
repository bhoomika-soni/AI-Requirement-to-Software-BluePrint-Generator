"""Registration, login, logout and profile routes."""

from typing import List, Optional, Tuple

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status
from sqlmodel import Session

from backend import config
from backend.database import get_session
from backend.dependencies import (
    AuthContext,
    check_csrf,
    get_current_auth,
    get_optional_auth,
    require_csrf,
    verify_origin,
)
from backend.models.auth_schemas import (
    AuthResponse,
    ChangePasswordRequest,
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    UserPublic,
)
from backend.models.database_models import User
from backend.security.passwords import verify_password
from backend.security.rate_limit import password_limiter
from backend.security.tokens import create_csrf_token
from backend.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


def _public(user: User) -> UserPublic:
    return UserPublic(id=user.id, name=user.name, email=user.email, created_at=user.created_at)


def _set_cookies(response: Response, access_token: str, session_id: str) -> str:
    csrf_token = create_csrf_token(session_id)
    max_age = config.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    for name, value, http_only in (
        (config.AUTH_COOKIE_NAME, access_token, True),
        # Readable by the frontend on purpose, so it can copy it into a header.
        (config.CSRF_COOKIE_NAME, csrf_token, False),
    ):
        response.set_cookie(
            name,
            value,
            max_age=max_age,
            path="/",
            secure=config.COOKIE_SECURE,
            httponly=http_only,
            samesite=config.COOKIE_SAMESITE,
        )
    return csrf_token


def _clear_cookies(response: Response) -> None:
    for name, http_only in ((config.AUTH_COOKIE_NAME, True), (config.CSRF_COOKIE_NAME, False)):
        response.delete_cookie(
            name,
            path="/",
            secure=config.COOKIE_SECURE,
            httponly=http_only,
            samesite=config.COOKIE_SAMESITE,
        )


def _client_address(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _count_attempt(limits: List[Tuple[str, int]]) -> None:
    """Record a password attempt against each key, or raise 429."""
    recorded = []
    for key, limit in limits:
        retry_after = password_limiter.hit(key, limit, config.LOGIN_WINDOW_SECONDS)
        if retry_after:
            for earlier in recorded:
                password_limiter.undo(earlier)
            raise HTTPException(
                status.HTTP_429_TOO_MANY_REQUESTS,
                "Too many attempts. Please try again later.",
                headers={"Retry-After": str(retry_after)},
            )
        recorded.append(key)


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_origin)],
)
def register(
    body: RegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_session),
):
    # Every request counts, successful or not.
    _count_attempt(
        [(f"register-ip:{_client_address(request)}", config.REGISTER_MAX_ATTEMPTS_PER_IP)]
    )
    try:
        user = auth_service.register_user(db, body.name, body.email, body.password)
    except auth_service.EmailAlreadyRegistered:
        raise HTTPException(status.HTTP_409_CONFLICT, "This email is already registered.")
    access_token, session_id = auth_service.start_session(db, user)
    csrf_token = _set_cookies(response, access_token, session_id)
    return AuthResponse(user=_public(user), csrf_token=csrf_token)


@router.post("/login", response_model=AuthResponse, dependencies=[Depends(verify_origin)])
def login(
    body: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_session),
):
    address = _client_address(request)
    account_key = f"login:{address}:{body.email}"
    address_key = f"login-ip:{address}"
    _count_attempt(
        [(account_key, config.LOGIN_MAX_ATTEMPTS), (address_key, config.LOGIN_MAX_ATTEMPTS_PER_IP)]
    )

    user = auth_service.authenticate_user(db, body.email, body.password)
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password.")

    try:
        access_token, session_id = auth_service.start_session(db, user)
    except auth_service.CredentialsChanged:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password.")
    password_limiter.reset(account_key)
    password_limiter.undo(address_key)
    csrf_token = _set_cookies(response, access_token, session_id)
    return AuthResponse(user=_public(user), csrf_token=csrf_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(verify_origin)])
def logout(
    auth: Optional[AuthContext] = Depends(get_optional_auth),
    x_csrf_token: Optional[str] = Header(default=None, alias=config.CSRF_HEADER_NAME),
    db: Session = Depends(get_session),
):
    # With no valid session there is nothing to revoke; just clear the cookies.
    if auth is not None:
        check_csrf(auth, x_csrf_token)
        auth_service.end_session(db, auth.session_id)
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    _clear_cookies(response)
    return response


@router.get("/me", response_model=AuthResponse)
def me(auth: AuthContext = Depends(get_current_auth)):
    return AuthResponse(user=_public(auth.user), csrf_token=create_csrf_token(auth.session_id))


@router.patch("/profile", response_model=UserPublic)
def update_profile(
    body: ProfileUpdateRequest,
    auth: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
):
    return _public(auth_service.update_name(db, auth.user, body.name))


@router.patch("/change-password", response_model=AuthResponse)
def change_password(
    body: ChangePasswordRequest,
    response: Response,
    auth: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_session),
):
    key = f"change-password:{auth.user.id}"
    _count_attempt([(key, config.LOGIN_MAX_ATTEMPTS)])
    if not verify_password(body.current_password, auth.user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Current password is incorrect.")
    password_limiter.reset(key)
    if body.new_password == body.current_password:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "New password must be different.")
    access_token, session_id = auth_service.change_password(db, auth.user, body.new_password)
    csrf_token = _set_cookies(response, access_token, session_id)
    return AuthResponse(user=_public(auth.user), csrf_token=csrf_token)
