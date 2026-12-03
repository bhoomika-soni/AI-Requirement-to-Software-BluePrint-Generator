"""Phase 2 unit tests: hashing, tokens, rate limiting and settings."""

from datetime import datetime, timedelta, timezone

import pytest

from backend import config
from backend.security.passwords import hash_password, verify_password
from backend.security.rate_limit import RateLimiter
from backend.security.tokens import (
    InvalidToken,
    create_access_token,
    create_csrf_token,
    csrf_token_is_valid,
    decode_access_token,
)


def _in(minutes):
    return datetime.now(timezone.utc) + timedelta(minutes=minutes)


def test_password_hash_is_salted_and_verifies():
    first = hash_password("correct horse")
    second = hash_password("correct horse")
    assert first != second
    assert "correct horse" not in first
    assert verify_password("correct horse", first)
    assert not verify_password("wrong horse", first)


@pytest.mark.parametrize("bad", ["", "plain", "scrypt$a$b$c$d$e", "md5$1$1$1$aaaa$aaaa"])
def test_malformed_hash_never_matches(bad):
    assert not verify_password("anything", bad)


def test_token_round_trip():
    assert decode_access_token(create_access_token(7, "session-a", _in(5))) == (7, "session-a")


def test_naive_expiry_is_treated_as_utc():
    naive = _in(5).replace(tzinfo=None)
    assert decode_access_token(create_access_token(7, "s", naive)) == (7, "s")


def test_expired_and_tampered_tokens_are_rejected():
    expired = create_access_token(7, "s", _in(-1))
    valid = create_access_token(7, "s", _in(5))
    header, payload, signature = valid.split(".")
    tampered = f"{header}.{payload}.{'A' if signature[0] != 'A' else 'B'}{signature[1:]}"
    for token in (expired, tampered, "not-a-token"):
        with pytest.raises(InvalidToken):
            decode_access_token(token)


def test_csrf_token_is_bound_to_its_session():
    token = create_csrf_token("session-a")
    assert csrf_token_is_valid("session-a", token)
    assert not csrf_token_is_valid("session-b", token)
    assert not csrf_token_is_valid("session-a", "ünicode")


def test_rate_limiter_blocks_then_recovers():
    now = [1000.0]
    limiter = RateLimiter(clock=lambda: now[0])
    assert [limiter.hit("k", 3, 60) for _ in range(3)] == [0, 0, 0]
    assert limiter.hit("k", 3, 60) > 0
    assert limiter.hit("other", 3, 60) == 0
    now[0] += 61
    assert limiter.hit("k", 3, 60) == 0


@pytest.mark.parametrize("secret", ["", "short", "replace-with-a-long-random-value"])
def test_weak_secret_is_refused(monkeypatch, secret):
    monkeypatch.setattr(config, "JWT_SECRET", secret)
    with pytest.raises(RuntimeError):
        config.validate_auth_settings()
