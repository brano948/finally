"""Lifespan startup and shutdown of the snapshot task."""

import asyncio
import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.db import Database
from app.main import create_app
from app.services import snapshots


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


def _install_stop_spy(source, monkeypatch, record):
    """Wrap source.stop to record state at the moment it is entered."""
    original = source.stop

    async def spy():
        record["entered"] = True
        record["task_done"] = getattr(record["app"].state, "snapshot_task", None) is not None and (
            record["app"].state.snapshot_task.done()
        )
        await original()

    monkeypatch.setattr(source, "stop", spy)


def _app_with_spy(tmp_path, monkeypatch, make_source, record, configure=None):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "spy.db"))

    def factory(cache):
        source = make_source(cache, {"AAPL": 100.0})
        if configure:
            configure(source)
        _install_stop_spy(source, monkeypatch, record)
        return source

    monkeypatch.setattr("app.main.create_market_data_source", factory)
    record["app"] = create_app()
    return record["app"]


def test_shutdown_stops_source_after_snapshot_task_done(tmp_path, monkeypatch, make_source):
    record = {}
    app = _app_with_spy(tmp_path, monkeypatch, make_source, record)
    with TestClient(app):
        pass
    assert record["task_done"] is True
    assert app.state.snapshot_task.cancelled() is True
    with pytest.raises(sqlite3.ProgrammingError):
        app.state.db.query("SELECT 1")


def test_db_init_failure_stops_source_and_closes_db(tmp_path, monkeypatch, make_source):
    def fail_init(self):
        raise RuntimeError("init boom")

    monkeypatch.setattr(Database, "init", fail_init)
    record = {}
    app = _app_with_spy(tmp_path, monkeypatch, make_source, record)
    with pytest.raises(RuntimeError, match="init boom"):
        with TestClient(app):
            pass
    assert record["entered"] is True
    with pytest.raises(sqlite3.ProgrammingError):
        app.state.db.query("SELECT 1")


def test_failed_source_start_creates_no_task_and_closes_db(tmp_path, monkeypatch, make_source):
    async def fail_start(tickers):
        raise RuntimeError("start boom")

    record = {}
    app = _app_with_spy(
        tmp_path,
        monkeypatch,
        make_source,
        record,
        configure=lambda source: monkeypatch.setattr(source, "start", fail_start),
    )
    with pytest.raises(RuntimeError, match="start boom"):
        with TestClient(app):
            pass
    assert record["entered"] is True
    assert getattr(app.state, "snapshot_task", None) is None
    with pytest.raises(sqlite3.ProgrammingError):
        app.state.db.query("SELECT 1")


def test_snapshot_loop_gets_interval_at_call_time(tmp_path, monkeypatch, make_source):
    intervals = []
    original = snapshots.snapshot_loop

    async def spy(db, cache, interval):
        intervals.append(interval)
        await original(db, cache, interval)

    async def wait_for_call():
        async with asyncio.timeout(5):
            while not intervals:
                await asyncio.sleep(0.01)

    monkeypatch.setattr(snapshots, "INTERVAL_SECONDS", 3600.0)
    monkeypatch.setattr(snapshots, "snapshot_loop", spy)
    monkeypatch.setenv("DB_PATH", str(tmp_path / "interval.db"))
    monkeypatch.setattr(
        "app.main.create_market_data_source",
        lambda cache: make_source(cache, {"AAPL": 100.0}),
    )
    with TestClient(create_app()) as c:
        c.portal.call(wait_for_call)
    assert intervals == [3600.0]
