"""A failed first market poll must not put a fabricated value into the history (CR-01)."""

import asyncio
import logging

from fastapi.testclient import TestClient

from app.db import Database
from app.main import create_app
from app.services import snapshots
from app.services.portfolio import record_snapshot as real_record


def _seed_held_position(path):
    db = Database(path)
    db.init()
    db.conn.execute(
        "INSERT INTO positions (id, user_id, ticker, quantity, avg_cost, updated_at) "
        "VALUES ('p1', 'default', 'AAPL', 10, 100.0, '2026-01-01T00:00:00+00:00')"
    )
    db.conn.commit()
    db.close()


async def _wait_for_ticks(ticks):
    async with asyncio.timeout(5):
        while not ticks:
            await asyncio.sleep(0.01)


def test_failed_startup_poll_writes_no_snapshot_row(tmp_path, monkeypatch, make_source, caplog):
    path = tmp_path / "startup.db"
    _seed_held_position(path)
    monkeypatch.setenv("DB_PATH", str(path))

    async def empty_start(tickers):
        """A failed first poll leaves the cache empty."""

    def factory(cache):
        source = make_source(cache, {})
        monkeypatch.setattr(source, "start", empty_start)
        return source

    ticks = []

    async def spy(db, cache):
        await real_record(db, cache)
        ticks.append(1)

    monkeypatch.setattr("app.main.create_market_data_source", factory)
    monkeypatch.setattr(snapshots, "record_snapshot", spy)
    monkeypatch.setattr(snapshots, "INTERVAL_SECONDS", 3600.0)
    app = create_app()
    with caplog.at_level(logging.WARNING):
        with TestClient(app) as c:
            c.portal.call(_wait_for_ticks, ticks)
            rows = app.state.db.query("SELECT 1 FROM portfolio_snapshots")
    assert rows == []
    assert "snapshot skipped" in caplog.text
