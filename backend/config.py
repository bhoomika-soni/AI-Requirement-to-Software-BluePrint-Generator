"""Application settings.

Values are read from real environment variables first, then from an optional
``.env`` file in the project root. The ``.env`` file is read without modifying
``os.environ``, so the behaviour of the existing LLM client is not affected.
"""

import os
from pathlib import Path

from dotenv import dotenv_values

PROJECT_ROOT = Path(__file__).resolve().parents[1]

_ENV_FILE_VALUES = dotenv_values(PROJECT_ROOT / ".env")


def get_setting(name: str, default: str) -> str:
    """Return a setting from the environment, the ``.env`` file, or *default*."""
    return os.getenv(name) or _ENV_FILE_VALUES.get(name) or default


def _get_bool(name: str, default: bool) -> bool:
    value = get_setting(name, "true" if default else "false").strip().lower()
    if value not in {"true", "false"}:
        raise ValueError(f"{name} must be 'true' or 'false'.")
    return value == "true"


# An absolute path means appforge.db is always created in the project root,
# no matter which directory the server is started from.
DEFAULT_DATABASE_URL = f"sqlite:///{(PROJECT_ROOT / 'appforge.db').as_posix()}"

DATABASE_URL = get_setting("DATABASE_URL", DEFAULT_DATABASE_URL)
DATABASE_ECHO = _get_bool("DATABASE_ECHO", False)

# --- Authentication ---------------------------------------------------------
JWT_SECRET = get_setting("JWT_SECRET", "")
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(get_setting("ACCESS_TOKEN_EXPIRE_MINUTES", "720"))

AUTH_COOKIE_NAME = "appforge_access_token"
CSRF_COOKIE_NAME = "appforge_csrf_token"
CSRF_HEADER_NAME = "X-CSRF-Token"

# Secure by default. Set COOKIE_SECURE=false only for local http development.
COOKIE_SECURE = _get_bool("COOKIE_SECURE", True)
COOKIE_SAMESITE = get_setting("COOKIE_SAMESITE", "lax").strip().lower()

ALLOWED_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in get_setting(
        "ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]

# Failed password attempts allowed inside the window before a 429 response.
LOGIN_MAX_ATTEMPTS = int(get_setting("LOGIN_MAX_ATTEMPTS", "5"))
LOGIN_MAX_ATTEMPTS_PER_IP = int(get_setting("LOGIN_MAX_ATTEMPTS_PER_IP", "20"))
LOGIN_WINDOW_SECONDS = int(get_setting("LOGIN_WINDOW_SECONDS", "900"))
# All registration requests per address inside the same window.
REGISTER_MAX_ATTEMPTS_PER_IP = int(get_setting("REGISTER_MAX_ATTEMPTS_PER_IP", "10"))


def validate_auth_settings() -> None:
    """Refuse to start with missing or unsafe authentication settings."""
    if len(JWT_SECRET) < 32 or JWT_SECRET.startswith("replace-"):
        raise RuntimeError(
            "JWT_SECRET is missing or too weak. Add a random value of at least "
            "32 characters to .env. Generate one with: "
            'python -c "import secrets; print(secrets.token_urlsafe(48))"'
        )
    if COOKIE_SAMESITE not in {"lax", "strict", "none"}:
        raise RuntimeError("COOKIE_SAMESITE must be lax, strict or none.")
    if COOKIE_SAMESITE == "none" and not COOKIE_SECURE:
        raise RuntimeError("COOKIE_SAMESITE=none requires COOKIE_SECURE=true.")
    if "*" in ALLOWED_ORIGINS:
        raise RuntimeError("ALLOWED_ORIGINS cannot contain '*' when cookies are used.")
