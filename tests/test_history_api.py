"""Phase 3 tests: projects, saved history, exports and user data isolation."""

import pytest
from fastapi.testclient import TestClient

from backend import config, database, main
from backend.security.rate_limit import password_limiter

PASSWORD = "s3cure-pass-123"
PROMPT = "Build a CRM with leads, contacts and sales pipelines"


@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = database.build_engine(f"sqlite:///{(tmp_path / 'history.db').as_posix()}")
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(config, "COOKIE_SECURE", False)
    monkeypatch.setattr(config, "COOKIE_SAMESITE", "lax")
    monkeypatch.setattr(config, "REGISTER_MAX_ATTEMPTS_PER_IP", 10)
    password_limiter.clear()
    main._spec_store.clear()
    with TestClient(main.app) as test_client:
        yield test_client
    password_limiter.clear()
    main._spec_store.clear()
    engine.dispose()


def _register(client, email="asha@example.com"):
    client.cookies.clear()
    response = client.post("/auth/register", json={"name": "Asha", "email": email, "password": PASSWORD})
    assert response.status_code == 201, response.text
    return {"X-CSRF-Token": response.json()["csrf_token"]}


def _login(client, email="asha@example.com"):
    client.cookies.clear()
    response = client.post("/auth/login", json={"email": email, "password": PASSWORD})
    assert response.status_code == 200, response.text
    return {"X-CSRF-Token": response.json()["csrf_token"]}


def _generate(client, headers, **extra):
    response = client.post("/compile/full", json={"prompt": PROMPT, **extra}, headers=headers)
    assert response.status_code == 200, response.text
    return response


def test_generation_saves_complete_blueprint(client):
    headers = _register(client)
    response = _generate(client, headers, project_name="Sales tool")
    body = response.json()
    assert set(body) == {"spec_id", "intent", "design", "validation", "generated_at"}
    saved = client.get(f"/blueprints/{response.headers['X-Blueprint-Id']}").json()
    assert saved["generated_content"] == body
    assert saved["validation_report"] == body["validation"]
    assert saved["original_requirement"] == PROMPT
    assert saved["project_name"] == "Sales tool"
    assert saved["created_at"].endswith(("Z", "+00:00"))


def test_history_survives_logout_login_and_restart(client):
    headers = _register(client)
    spec_id = _generate(client, headers).json()["spec_id"]
    assert client.post("/auth/logout", headers=headers).status_code == 204
    assert client.get("/blueprints").status_code == 401
    _login(client)
    main._spec_store.clear()  # what a server restart does
    assert client.get("/blueprints").json()["total"] == 1
    assert client.get(f"/export/json/{spec_id}").json()["spec_id"] == spec_id
    markdown = client.get(f"/export/markdown/{spec_id}")
    assert markdown.status_code == 200 and spec_id in markdown.text


def test_opening_a_blueprint_does_not_regenerate(client, monkeypatch):
    headers = _register(client)
    blueprint_id = _generate(client, headers).headers["X-Blueprint-Id"]

    def fail(*args, **kwargs):
        raise AssertionError("pipeline must not run")

    monkeypatch.setattr(main, "extract_intent", fail)
    assert client.get(f"/blueprints/{blueprint_id}").status_code == 200


def test_project_create_list_detail_delete(client):
    headers = _register(client)
    created = client.post(
        "/projects", json={"project_name": "CRM", "original_requirement": PROMPT}, headers=headers
    )
    assert created.status_code == 201, created.text
    project_id = created.json()["id"]
    _generate(client, headers, project_id=project_id)
    _generate(client, headers, project_id=project_id)
    assert client.get("/projects").json()["total"] == 1
    detail = client.get(f"/projects/{project_id}").json()
    assert detail["blueprint_count"] == 2 and len(detail["blueprints"]) == 2
    assert client.delete(f"/projects/{project_id}", headers=headers).status_code == 204
    assert client.get(f"/projects/{project_id}").status_code == 404
    assert client.get("/blueprints").json()["total"] == 0


def test_different_requirement_cannot_join_a_project(client):
    headers = _register(client)
    project_id = _generate(client, headers).headers["X-Project-Id"]
    response = client.post(
        "/compile/full", json={"prompt": "Build a blog", "project_id": int(project_id)}, headers=headers
    )
    assert response.status_code == 409


def test_delete_blueprint_keeps_project_and_removes_export(client):
    headers = _register(client)
    response = _generate(client, headers)
    blueprint_id = response.headers["X-Blueprint-Id"]
    spec_id = response.json()["spec_id"]
    assert client.delete(f"/blueprints/{blueprint_id}", headers=headers).status_code == 204
    assert client.get(f"/blueprints/{blueprint_id}").status_code == 404
    assert client.get(f"/export/json/{spec_id}").status_code == 404
    assert client.get("/projects").json()["total"] == 1


def test_search_by_project_name(client):
    headers = _register(client)
    _generate(client, headers, project_name="Sales CRM")
    _generate(client, headers, project_name="100% Clinic")
    for path in ("/blueprints", "/projects"):
        assert client.get(path, params={"search": "sales"}).json()["total"] == 1
        # Wildcard characters are searched literally.
        assert client.get(path, params={"search": "%"}).json()["total"] == 1
        assert client.get(path, params={"search": "_"}).json()["total"] == 0
    page = client.get("/blueprints", params={"limit": 1}).json()
    assert page["total"] == 2 and len(page["items"]) == 1


def test_users_cannot_touch_each_others_records(client):
    owner = _register(client)
    response = _generate(client, owner)
    project_id = response.headers["X-Project-Id"]
    blueprint_id = response.headers["X-Blueprint-Id"]
    spec_id = response.json()["spec_id"]

    other = _register(client, "ravi@example.com")
    assert client.get("/projects").json()["total"] == 0
    assert client.get("/blueprints").json()["total"] == 0
    assert client.get(f"/projects/{project_id}").status_code == 404
    assert client.get(f"/blueprints/{blueprint_id}").status_code == 404
    assert client.delete(f"/projects/{project_id}", headers=other).status_code == 404
    assert client.delete(f"/blueprints/{blueprint_id}", headers=other).status_code == 404
    assert client.get(f"/export/json/{spec_id}").status_code == 404
    attempt = client.post(
        "/compile/full", json={"prompt": PROMPT, "project_id": int(project_id)}, headers=other
    )
    assert attempt.status_code == 404

    client.cookies.clear()
    assert client.get(f"/export/markdown/{spec_id}").status_code == 404

    _login(client)
    assert client.get(f"/blueprints/{blueprint_id}").status_code == 200


def test_anonymous_generation_still_works_and_saves_nothing(client):
    response = client.post("/compile/full", json={"prompt": PROMPT})
    assert response.status_code == 200
    assert "X-Blueprint-Id" not in response.headers
    assert client.get(f"/export/json/{response.json()['spec_id']}").status_code == 200
    _register(client)
    assert client.get("/blueprints").json()["total"] == 0


def test_logged_in_generation_needs_csrf_and_valid_session(client):
    _register(client)
    assert client.post("/compile/full", json={"prompt": PROMPT}).status_code == 403
    assert client.get("/blueprints").json()["total"] == 0
    client.cookies.clear()
    client.cookies.set(config.AUTH_COOKIE_NAME, "expired-or-bad")
    assert client.post("/compile/full", json={"prompt": PROMPT}).status_code == 401


@pytest.mark.parametrize("path", ["/projects", "/blueprints", "/projects/1", "/blueprints/1"])
def test_history_requires_login(client, path):
    assert client.get(path).status_code == 401
