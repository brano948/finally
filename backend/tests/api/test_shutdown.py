"""Lifespan startup and shutdown of the snapshot task."""

import asyncio
import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


async def _wait_for_row(db):
    async with asyncio.timeout(5):
        while db.query_one("SELECT 1 FROM portfolio_snapshots LIMIT 1") is None:
            await asyncio.sleep(0.01)


def test_lifespan_runs_snapshot_task_end_to_end(tmp_path, monkeypatch, make_source):
    """The task writes a startup row while running and is cancelled on shutdown."""
    monkeypatch.setenv("DB_PATH", str(tmp_path / "e2e.db"))
    monkeypatch.setattr(
        "app.main.create_market_data_source",
        lambda cache: make_source(cache, {"AAPL": 100.0}),
    )
    app = create_app()
    with TestClient(app) as c:
        c.portal.call(_wait_for_row, app.state.db)
        assert not app.state.snapshot_task.done()
    assert app.state.snapshot_task.cancelled()
    with pytest.raises(sqlite3.ProgrammingError):
        app.state.db.query("SELECT 1")
