"""Password hashing with scrypt from the Python standard library."""

import base64
import hashlib
import hmac
import secrets

# 16 MiB of memory per hash (N=2**14, r=8) with 5 passes.
_N = 2**14
_R = 8
_P = 5
_KEY_LENGTH = 32


def _derive(password: str, salt: bytes, n: int, r: int, p: int) -> bytes:
    return hashlib.scrypt(
        password.encode("utf-8"), salt=salt, n=n, r=r, p=p, dklen=_KEY_LENGTH
    )


def hash_password(password: str) -> str:
    """Return ``scrypt$n$r$p$salt$key``. A new random salt is used each time."""
    salt = secrets.token_bytes(16)
    key = _derive(password, salt, _N, _R, _P)
    return "$".join(
        [
            "scrypt",
            str(_N),
            str(_R),
            str(_P),
            base64.b64encode(salt).decode("ascii"),
            base64.b64encode(key).decode("ascii"),
        ]
    )


def verify_password(password: str, stored_hash: str) -> bool:
    """Check a password in constant time. Malformed hashes never match."""
    try:
        scheme, n, r, p, salt, key = stored_hash.split("$")
        if scheme != "scrypt":
            return False
        expected = base64.b64decode(key, validate=True)
        actual = _derive(password, base64.b64decode(salt, validate=True), int(n), int(r), int(p))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(actual, expected)
