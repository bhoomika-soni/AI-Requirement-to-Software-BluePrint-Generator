"""Phase 2 API tests: registration, login, logout, CSRF and profile."""

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from backend import config, database
from backend.main import app
from backend.services import auth_service
from backend.security.rate_limit import password_limiter

PASSWORD = "s3cure-pass-123"
ACCOUNT = {"name": "Asha", "email": "asha@example.com", "password": PASSWORD}


@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = database.build_engine(f"sqlite:///{(tmp_path / 'auth.db').as_posix()}")
    monkeypatch.setattr(database, "engine", engine)
    # The test client talks plain http, so Secure cookies would not be sent.
    monkeypatch.setattr(config, "COOKIE_SECURE", False)
    monkeypatch.setattr(config, "COOKIE_SAMESITE", "lax")
    monkeypatch.setattr(config, "LOGIN_MAX_ATTEMPTS", 5)
    monkeypatch.setattr(config, "LOGIN_MAX_ATTEMPTS_PER_IP", 20)
    monkeypatch.setattr(config, "REGISTER_MAX_ATTEMPTS_PER_IP", 10)
    password_limiter.clear()
    with TestClient(app) as test_client:
        yield test_client
    password_limiter.clear()
    engine.dispose()


def _register(client):
    response = client.post("/auth/register", json=ACCOUNT)
    assert response.status_code == 201, response.text
    return {"X-CSRF-Token": response.json()["csrf_token"]}


def _login(client, password=PASSWORD):
    return client.post("/auth/login", json={"email": ACCOUNT["email"], "password": password})


def test_register_logs_in_and_hides_password(client):
    response = client.post("/auth/register", json=ACCOUNT)
    assert response.status_code == 201
    assert set(response.json()["user"]) == {"id", "name", "email", "created_at"}
    cookies = response.headers.get_list("set-cookie")
    access = next(c for c in cookies if c.startswith(config.AUTH_COOKIE_NAME))
    assert "httponly" in access.lower() and "samesite=lax" in access.lower()
    assert client.get("/auth/me").json()["user"]["email"] == ACCOUNT["email"]


def test_secure_flag_is_set_when_enabled(client, monkeypatch):
    monkeypatch.setattr(config, "COOKIE_SECURE", True)
    response = client.post("/auth/register", json=ACCOUNT)
    assert all("secure" in c.lower() for c in response.headers.get_list("set-cookie"))


def test_duplicate_email_is_rejected_ignoring_case(client):
    _register(client)
    again = dict(ACCOUNT, email="  ASHA@Example.com ")
    assert client.post("/auth/register", json=again).status_code == 409


def test_validation_errors_do_not_echo_password(client):
    response = client.post("/auth/register", json={"name": " ", "email": "bad", "password": "tiny"})
    assert response.status_code == 422
    assert "tiny" not in response.text
    assert {item["loc"][-1] for item in response.json()["detail"]} == {"name", "email", "password"}


def test_wrong_password_and_unknown_email_look_the_same(client):
    _register(client)
    client.cookies.clear()
    wrong = _login(client, "nope-nope")
    unknown = client.post("/auth/login", json={"email": "x@example.com", "password": "nope-nope"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_login_then_logout_revokes_the_token(client):
    _register(client)
    client.cookies.clear()
    headers = {"X-CSRF-Token": _login(client).json()["csrf_token"]}
    stolen = client.cookies.get(config.AUTH_COOKIE_NAME)
    assert client.post("/auth/logout", headers=headers).status_code == 204
    assert client.get("/auth/me").status_code == 401
    client.cookies.set(config.AUTH_COOKIE_NAME, stolen)
    assert client.get("/auth/me").status_code == 401


def test_protected_routes_require_login(client):
    assert client.get("/auth/me").status_code == 401
    assert client.patch("/auth/profile", json={"name": "x"}).status_code == 401


def test_state_changes_require_csrf_token(client):
    headers = _register(client)
    assert client.patch("/auth/profile", json={"name": "New"}).status_code == 403
    assert client.patch("/auth/profile", json={"name": "New"}, headers={"X-CSRF-Token": "bad"}).status_code == 403
    assert client.post("/auth/logout").status_code == 403
    updated = client.patch("/auth/profile", json={"name": "New"}, headers=headers)
    assert updated.status_code == 200 and updated.json()["name"] == "New"


def test_foreign_origin_is_rejected(client):
    evil = {"Origin": "https://evil.example"}
    assert client.post("/auth/register", json=ACCOUNT, headers=evil).status_code == 403
    allowed = {"Origin": config.ALLOWED_ORIGINS[0]}
    assert client.post("/auth/register", json=ACCOUNT, headers=allowed).status_code == 201


def test_change_password_signs_out_other_sessions(client):
    _register(client)
    other_device = client.cookies.get(config.AUTH_COOKIE_NAME)
    client.cookies.clear()
    headers = {"X-CSRF-Token": _login(client).json()["csrf_token"]}
    body = {"current_password": PASSWORD, "new_password": "another-pass-456"}
    assert client.patch("/auth/change-password", json=body, headers=headers).status_code == 200
    assert client.get("/auth/me").status_code == 200
    current = client.cookies.get(config.AUTH_COOKIE_NAME)
    client.cookies.clear()
    client.cookies.set(config.AUTH_COOKIE_NAME, other_device)
    assert client.get("/auth/me").status_code == 401
    assert current != other_device
    client.cookies.clear()
    assert _login(client).status_code == 401
    assert _login(client, "another-pass-456").status_code == 200


def test_repeated_failed_logins_are_limited(client):
    _register(client)
    client.cookies.clear()
    for _ in range(5):
        assert _login(client, "wrong-password").status_code == 401
    blocked = _login(client)
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0


def test_registration_is_limited_per_address(client):
    _register(client)
    for _ in range(9):
        assert client.post("/auth/register", json=ACCOUNT).status_code == 409
    assert client.post("/auth/register", json=ACCOUNT).status_code == 429


def test_login_overtaken_by_password_change_gets_no_session(client):
    _register(client)
    with Session(database.engine) as slow, Session(database.engine) as fast:
        stale_user = auth_service.authenticate_user(slow, ACCOUNT["email"], PASSWORD)
        user = auth_service.find_user_by_email(fast, ACCOUNT["email"])
        auth_service.change_password(fast, user, "another-pass-456")
        with pytest.raises(auth_service.CredentialsChanged):
            auth_service.start_session(slow, stale_user)
