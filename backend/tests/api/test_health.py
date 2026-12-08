"""Health route and lifespan startup tests."""

import asyncio
import logging
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.db import Database
from app.main import create_app
from app.market import PriceCache, create_market_data_source


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_lifespan_creates_db_and_tracks_tickers(client, tmp_path):
    """The lifespan creates the DB file and starts the source on the ten default tickers."""
    assert (tmp_path / "test.db").exists()
    assert len(client.app.state.source.get_tickers()) == 10


def test_create_app_state_holds_cache_and_source(client):
    """create_app creates the shared cache; the lifespan's source start seeds it."""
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


def test_api_routes_registered(client):
    """The health and trade routes are both mounted under /api."""
    paths = [r.path for r in client.app.routes if r.path.startswith("/api")]
    assert "/api/health" in paths
    assert "/api/portfolio/trade" in paths


def test_massive_source_logged_without_key(monkeypatch, caplog):
    """The factory logs the Massive source name and never the key."""
    monkeypatch.setenv("MASSIVE_API_KEY", "test-key-do-not-log")
    with caplog.at_level(logging.INFO):
        create_market_data_source(PriceCache())
    assert "Massive API" in caplog.text
    assert "test-key-do-not-log" not in caplog.text


def test_failed_start_closes_database(monkeypatch, tmp_path):
    """A source start that raises re-raises and still closes the database."""
    monkeypatch.setenv("DB_PATH", str(tmp_path / "f.db"))
    fake = AsyncMock()
    fake.start.side_effect = RuntimeError("boom")
    monkeypatch.setattr("app.main.create_market_data_source", lambda cache: fake)
    app = create_app()
    with pytest.raises(RuntimeError, match="boom"):
        with TestClient(app):
            pass
    with pytest.raises(sqlite3.ProgrammingError):
        app.state.db.query("SELECT 1")
    with pytest.raises(sqlite3.ProgrammingError):
        app.state.db.conn.execute("SELECT 1")


async def _clear_watchlist(db):
    async with db.write() as conn:
        conn.execute("DELETE FROM watchlist")


def test_empty_watchlist_starts_with_no_tickers(tmp_path, monkeypatch):
    """A database with no watchlist rows starts the source with zero tickers."""
    path = tmp_path / "empty.db"
    db = Database(path)
    db.init()
    asyncio.run(_clear_watchlist(db))
    db.close()
    monkeypatch.setenv("DB_PATH", str(path))
    with TestClient(create_app()) as client:
        assert len(client.app.state.source.get_tickers()) == 0


def test_concurrent_health_requests(client):
    """Twenty parallel health requests all return 200 with the same body."""
    with ThreadPoolExecutor(max_workers=20) as pool:
        responses = list(pool.map(lambda _: client.get("/api/health"), range(20)))
    assert [r.status_code for r in responses] == [200] * 20
    assert [r.json() for r in responses] == [{"status": "ok"}] * 20
