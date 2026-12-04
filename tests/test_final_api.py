"""Phase 6 integration tests: all five stages, caching and error handling."""

import pytest
from fastapi.testclient import TestClient

from backend import database, main


@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = database.build_engine(f"sqlite:///{(tmp_path / 'final.db').as_posix()}")
    monkeypatch.setattr(database, "engine", engine)
    main._spec_store.clear()
    with TestClient(main.app) as test_client:
        yield test_client
    main._spec_store.clear()
    engine.dispose()


def test_all_five_stages_run_once(client, monkeypatch):
    seen = []
    names = ["extract_intent", "generate_design", "enrich_schemas", "check_consistency", "assemble_final"]
    for name in names:
        original = getattr(main, name)

        def wrapper(*args, _name=name, _original=original, **kwargs):
            seen.append(_name)
            return _original(*args, **kwargs)

        monkeypatch.setattr(main, name, wrapper)
    assert client.post("/compile/full", json={"prompt": "Build a CRM"}).status_code == 200
    assert seen == names


def test_generation_error_does_not_leak_details(client, monkeypatch):
    def fail(*args, **kwargs):
        raise ValueError("secret internal detail")

    monkeypatch.setattr(main, "extract_intent", fail)
    response = client.post("/compile/full", json={"prompt": "x"})
    assert response.status_code == 500
    assert "secret" not in response.text


def test_anonymous_cache_keeps_only_newest(client, monkeypatch):
    monkeypatch.setattr(main, "MAX_CACHED_SPECS", 2)
    ids = [client.post("/compile/full", json={"prompt": "Build a CRM"}).json()["spec_id"] for _ in range(3)]
    assert client.get(f"/export/json/{ids[0]}").status_code == 404
    assert client.get(f"/export/json/{ids[2]}").status_code == 200
