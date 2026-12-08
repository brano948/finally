"""API test client running the real app on a temporary database."""

import asyncio

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


async def wait_for_startup_row(db):
    """Block until the lifespan's first snapshot row exists."""
    async with asyncio.timeout(5):
        while db.query_one("SELECT 1 FROM portfolio_snapshots LIMIT 1") is None:
            await asyncio.sleep(0.01)


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("STATIC_DIR", str(tmp_path / "no-static"))
    with TestClient(create_app()) as c:
        yield c


@pytest.fixture
def frozen_client(tmp_path, monkeypatch, make_source):
    """Real app, frozen prices (AAPL at 100.0), startup row written, 30 s tick disabled."""
    monkeypatch.setenv("DB_PATH", str(tmp_path / "frozen.db"))
    monkeypatch.setenv("STATIC_DIR", str(tmp_path / "no-static"))
    monkeypatch.setattr(
        "app.main.create_market_data_source",
        lambda cache: make_source(cache, {"AAPL": 100.0}),
    )
    monkeypatch.setattr("app.services.snapshots.INTERVAL_SECONDS", 3600.0)
    with TestClient(create_app()) as c:
        c.portal.call(wait_for_startup_row, c.app.state.db)
        yield c
