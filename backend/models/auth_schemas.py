"""Request and response models for authentication."""

import re
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s.]+(\.[^@\s.]+)+$")

PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128


def _clean_email(value: str) -> str:
    value = value.strip().lower()
    if not _EMAIL_PATTERN.match(value):
        raise ValueError("Enter a valid email address.")
    return value


def _clean_name(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("Name cannot be blank.")
    return value


def _check_new_password(value: str) -> str:
    if not value.strip():
        raise ValueError("Password cannot be only spaces.")
    return value


class RegisterRequest(BaseModel):
    name: str = Field(max_length=100)
    email: str = Field(max_length=254)
    password: str = Field(min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH)

    _name = field_validator("name")(_clean_name)
    _email = field_validator("email")(_clean_email)
    _password = field_validator("password")(_check_new_password)


class LoginRequest(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(min_length=1, max_length=PASSWORD_MAX_LENGTH)

    _email = field_validator("email")(_clean_email)


class ProfileUpdateRequest(BaseModel):
    name: str = Field(max_length=100)

    _name = field_validator("name")(_clean_name)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=PASSWORD_MAX_LENGTH)
    new_password: str = Field(min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH)

    _password = field_validator("new_password")(_check_new_password)


class UserPublic(BaseModel):
    """The only user fields ever sent to a client. No password hash."""

    id: int
    name: str
    email: str
    created_at: datetime


class AuthResponse(BaseModel):
    user: UserPublic
    # Send this back in the X-CSRF-Token header on PATCH requests and logout.
    csrf_token: str
