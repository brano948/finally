"""Snapshot loop: interval, failure survival, empty portfolio and row ordering."""

import asyncio
import logging
from contextlib import suppress

import pytest

from app.services.portfolio import record_snapshot as real_record
from app.services.snapshots import INTERVAL_SECONDS, snapshot_loop


def count_rows(db) -> int:
    return db.query_one("SELECT COUNT(*) AS n FROM portfolio_snapshots")["n"]


async def wait_for_rows(db, before, wanted):
    async with asyncio.timeout(5):
        while count_rows(db) - before < wanted:
            await asyncio.sleep(0.01)


async def stop(task):
    task.cancel()
    with suppress(asyncio.CancelledError):
        await task


async def test_loop_writes_rows_at_interval(db, cache):
    cache.update("AAPL", 100.0)
    before = count_rows(db)
    task = asyncio.create_task(snapshot_loop(db, cache, 0.01))
    await wait_for_rows(db, before, 3)
    await stop(task)
    assert count_rows(db) - before >= 3


async def test_loop_survives_failing_snapshot(db, cache, monkeypatch, caplog):
    calls = []

    async def flaky(db_, cache_):
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("boom")
        await real_record(db_, cache_)

    monkeypatch.setattr("app.services.snapshots.record_snapshot", flaky)
    before = count_rows(db)
    with caplog.at_level(logging.ERROR):
        task = asyncio.create_task(snapshot_loop(db, cache, 0.01))
        await wait_for_rows(db, before, 1)
        assert not task.done()
        await stop(task)
    assert "snapshot failed" in caplog.text


async def test_snapshot_with_no_positions_equals_cash(db, cache):
    await real_record(db, cache)
    row = db.query_one(
        "SELECT total_value FROM portfolio_snapshots ORDER BY recorded_at DESC LIMIT 1"
    )
    assert row["total_value"] == pytest.approx(10000.0, abs=0.01)


async def test_snapshot_skipped_when_held_ticker_unpriced(db, cache):
    db.conn.execute(
        "INSERT INTO positions (id, user_id, ticker, quantity, avg_cost, updated_at) "
        "VALUES ('p1', 'default', 'AAPL', 10, 100.0, '2026-01-01T00:00:00+00:00')"
    )
    db.conn.commit()
    before = count_rows(db)
    await real_record(db, cache)
    assert count_rows(db) == before


async def test_rows_ordered_by_recorded_at(db, cache):
    before = count_rows(db)
    task = asyncio.create_task(snapshot_loop(db, cache, 0.01))
    await wait_for_rows(db, before, 3)
    await stop(task)
    by_rowid = db.query("SELECT recorded_at FROM portfolio_snapshots ORDER BY rowid")
    by_time = db.query("SELECT recorded_at FROM portfolio_snapshots ORDER BY recorded_at")
    assert [r["recorded_at"] for r in by_rowid] == [r["recorded_at"] for r in by_time]


def test_interval_constant_is_30_seconds():
    assert INTERVAL_SECONDS == 30
