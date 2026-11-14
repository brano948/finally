"""API test fixtures: app on a temp database with the simulator."""

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path, monkeypatch):
    """TestClient with lifespan running against a fresh temp SQLite file."""
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.delenv("MASSIVE_API_KEY", raising=False)
    monkeypatch.setenv("STATIC_DIR", str(tmp_path / "static"))
    from app.main import create_app

    with TestClient(create_app()) as c:
        yield c
