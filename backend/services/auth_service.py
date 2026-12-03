"""User accounts and login sessions."""

import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple

from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from backend import config
from backend.models.database_models import AuthSession, User
from backend.security.passwords import hash_password, verify_password
from backend.security.tokens import create_access_token

# Verified when an email is unknown, so both failures take similar time.
_DUMMY_HASH = hash_password(secrets.token_urlsafe(16))


class EmailAlreadyRegistered(Exception):
    pass


class CredentialsChanged(Exception):
    """The password changed while a login was in progress."""


def _now() -> datetime:
    """Naive UTC, comparable with values read back from SQLite."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def find_user_by_email(db: Session, email: str) -> Optional[User]:
    return db.exec(select(User).where(User.email == email)).first()


def register_user(db: Session, name: str, email: str, password: str) -> User:
    if find_user_by_email(db, email):
        raise EmailAlreadyRegistered()
    user = User(name=name, email=email, password_hash=hash_password(password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError as error:
        # Another request registered the same email in the meantime.
        db.rollback()
        raise EmailAlreadyRegistered() from error
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> Optional[User]:
    user = find_user_by_email(db, email)
    if user is None:
        verify_password(password, _DUMMY_HASH)
        return None
    return user if verify_password(password, user.password_hash) else None


def start_session(db: Session, user: User) -> Tuple[str, str]:
    """Create a login session and return ``(access_token, session_id)``."""
    user_id = user.id
    verified_hash = user.password_hash
    now = _now()
    db.execute(
        delete(AuthSession).where(
            AuthSession.user_id == user_id, AuthSession.expires_at <= now
        )
    )
    session_id = secrets.token_urlsafe(32)
    expires_at = now + timedelta(minutes=config.ACCESS_TOKEN_EXPIRE_MINUTES)
    db.add(AuthSession(id=session_id, user_id=user_id, expires_at=expires_at))
    # The flush takes SQLite's write lock, so this re-read cannot be overtaken
    # by a password change before the commit.
    db.flush()
    current_hash = db.exec(select(User.password_hash).where(User.id == user_id)).one()
    if current_hash != verified_hash:
        db.rollback()
        raise CredentialsChanged()
    db.commit()
    return create_access_token(user_id, session_id, expires_at), session_id


def find_active_user(db: Session, user_id: int, session_id: str) -> Optional[User]:
    record = db.get(AuthSession, session_id)
    if record is None or record.user_id != user_id or record.expires_at <= _now():
        return None
    return db.get(User, user_id)


def end_session(db: Session, session_id: str) -> None:
    db.execute(delete(AuthSession).where(AuthSession.id == session_id))
    db.commit()


def update_name(db: Session, user: User, name: str) -> User:
    user.name = name
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def change_password(db: Session, user: User, new_password: str) -> Tuple[str, str]:
    """Save the new password, sign out every session and start a fresh one."""
    user.password_hash = hash_password(new_password)
    db.add(user)
    db.execute(delete(AuthSession).where(AuthSession.user_id == user.id))
    # start_session commits, so all three changes are saved together.
    return start_session(db, user)
