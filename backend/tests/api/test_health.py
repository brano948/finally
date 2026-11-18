"""Health route and lifespan startup tests."""

import logging

from fastapi.testclient import TestClient

from app.main import create_app
from app.market import PriceCache


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_lifespan_creates_db_and_tracks_tickers(client, tmp_path):
    """The lifespan creates the DB file and starts the source on the ten default tickers."""
    assert (tmp_path / "test.db").exists()
    assert len(client.app.state.source.get_tickers()) == 10


def test_lifespan_creates_cache_and_source(client):
    """The lifespan, not create_app, owns the shared cache; the simulator seeds it."""
    assert isinstance(client.app.state.cache, PriceCache)
    assert len(client.app.state.cache) == 10


def test_startup_log_names_simulator(monkeypatch, caplog, tmp_path):
    """Startup logs which market source is active."""
    monkeypatch.setenv("DB_PATH", str(tmp_path / "t.db"))
    with caplog.at_level(logging.INFO):
        with TestClient(create_app()):
            pass
    assert "GBM simulator" in caplog.text


def test_db_created_at_db_path(tmp_path, monkeypatch):
    """DB_PATH is honoured and its missing parent folders are created."""
    path = tmp_path / "nested" / "dir" / "custom.db"
    monkeypatch.setenv("DB_PATH", str(path))
    with TestClient(create_app()):
        pass
    assert path.exists()


def test_exactly_one_api_route(client):
    """Health is the only route under /api in Phase 1."""
    paths = [r.path for r in client.app.routes if r.path.startswith("/api")]
    assert paths == ["/api/health"]
