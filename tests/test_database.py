"""Phase 1 tests: SQLite initialisation, constraints and app startup."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from backend import database
from backend.models.database_models import Blueprint, Project, User


@pytest.fixture
def test_engine(tmp_path):
    """A throwaway database, so tests never touch appforge.db."""
    engine = database.build_engine(f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    database.init_db(engine)
    yield engine
    engine.dispose()


def _add(session, record):
    session.add(record)
    session.commit()
    session.refresh(record)
    return record


def _user(session, email="asha@example.com"):
    return _add(session, User(name="Asha", email=email, password_hash="not-a-real-hash"))


def _project(session, user):
    return _add(session, Project(user_id=user.id, project_name="Demo", original_requirement="Build a CRM"))


def _blueprint(session, project, user_id):
    return _add(
        session,
        Blueprint(
            project_id=project.id,
            user_id=user_id,
            generated_content={"spec_id": "abc", "design": {"db_tables": []}},
            validation_report={"validation_passed": True},
        ),
    )


def test_init_creates_tables_and_can_run_twice(test_engine):
    database.init_db(test_engine)
    assert {"users", "projects", "blueprints"} <= set(inspect(test_engine).get_table_names())


def test_blueprint_json_round_trip(test_engine):
    with Session(test_engine) as session:
        user = _user(session)
        blueprint_id = _blueprint(session, _project(session, user), user.id).id
    with Session(test_engine) as session:
        saved = session.get(Blueprint, blueprint_id)
        assert saved.generated_content["spec_id"] == "abc"
        assert saved.validation_report["validation_passed"] is True


def test_duplicate_email_is_rejected(test_engine):
    with Session(test_engine) as session:
        _user(session)
        with pytest.raises(IntegrityError):
            _user(session)


def test_project_requires_existing_user(test_engine):
    with Session(test_engine) as session:
        with pytest.raises(IntegrityError):
            _add(session, Project(user_id=999, project_name="x", original_requirement="y"))


def test_blueprint_owner_must_match_project_owner(test_engine):
    with Session(test_engine) as session:
        owner = _user(session)
        other = _user(session, "ravi@example.com")
        project = _project(session, owner)
        with pytest.raises(IntegrityError):
            _blueprint(session, project, other.id)


@pytest.mark.parametrize("parent", ["project", "user"])
def test_delete_cascades_to_blueprints(test_engine, parent):
    with Session(test_engine) as session:
        user = _user(session)
        project = _project(session, user)
        _blueprint(session, project, user.id)
        session.delete(project if parent == "project" else user)
        session.commit()
        assert session.exec(select(Blueprint)).all() == []


def test_app_startup_initialises_database_and_compile_still_works(tmp_path, monkeypatch):
    engine = database.build_engine(f"sqlite:///{(tmp_path / 'app.db').as_posix()}")
    monkeypatch.setattr(database, "engine", engine)
    from backend.main import app

    with TestClient(app) as client:
        assert "users" in inspect(engine).get_table_names()
        response = client.post("/compile/full", json={"prompt": "Build a CRM with leads"})
        assert response.status_code == 200
        body = response.json()
        assert set(body) == {"spec_id", "intent", "design", "validation", "generated_at"}
        spec_id = body["spec_id"]
        assert client.get(f"/export/json/{spec_id}").status_code == 200
        assert client.get(f"/export/markdown/{spec_id}").status_code == 200
    engine.dispose()
