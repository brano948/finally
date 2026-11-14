"""Tests for data-access helpers."""

import asyncio
import sqlite3

import pytest

from db import queries as q
from db import write_tx


async def test_apply_trade_buy_then_sell_all(db_file):
    await write_tx(q.apply_trade, "AAPL", "buy", 10, 100.0, 9000.0, (10, 100.0))
    assert q.get_cash() == 9000.0
    assert q.get_position("AAPL")["quantity"] == 10
    await write_tx(q.apply_trade, "AAPL", "sell", 10, 110.0, 10100.0, None)
    assert q.get_position("AAPL") is None
    assert q.get_cash() == 10100.0


async def test_apply_trade_rolls_back_on_failure(db_file):
    with pytest.raises(sqlite3.IntegrityError):
        await write_tx(q.apply_trade, "AAPL", "bogus", 1, 100.0, 5000.0, (1, 100.0))
    assert q.get_cash() == 10000.0
    assert q.list_positions() == []


async def test_upsert_position_updates_existing(db_file):
    await write_tx(q.upsert_position, "MSFT", 1, 10.0)
    await write_tx(q.upsert_position, "MSFT", 3, 12.0)
    positions = q.list_positions()
    assert len(positions) == 1
    assert (positions[0]["quantity"], positions[0]["avg_cost"]) == (3, 12.0)


async def test_watchlist_add_remove(db_file):
    assert await write_tx(q.add_watchlist, "PYPL") is True
    assert await write_tx(q.add_watchlist, "PYPL") is False
    assert q.list_watchlist()[-1] == "PYPL"
    assert await write_tx(q.remove_watchlist, "PYPL") is True
    assert await write_tx(q.remove_watchlist, "PYPL") is False


async def test_chat_roundtrip_and_limit(db_file):
    await write_tx(q.insert_chat, "user", "hi")
    await write_tx(q.insert_chat, "assistant", "hello", {"trades": [], "watchlist_changes": []})
    msgs = q.list_chat()
    assert [m["role"] for m in msgs] == ["user", "assistant"]
    assert msgs[0]["actions"] is None
    assert msgs[1]["actions"] == {"trades": [], "watchlist_changes": []}
    assert [m["content"] for m in q.list_chat(limit=1)] == ["hello"]


async def test_snapshots_filtered_by_time(db_file):
    await write_tx(q.insert_snapshot, 10000.0)
    assert len(q.list_snapshots("1970-01-01")) == 1
    assert q.list_snapshots("9999-01-01") == []


async def test_reset_all(db_file):
    await write_tx(q.apply_trade, "AAPL", "buy", 1, 100.0, 9900.0, (1, 100.0))
    await write_tx(q.insert_snapshot, 9900.0)
    await write_tx(q.insert_chat, "user", "hi")
    await write_tx(q.remove_watchlist, "AAPL")
    await write_tx(q.reset_all)
    assert q.get_cash() == 10000.0
    assert q.list_positions() == []
    assert q.list_snapshots("1970-01-01") == []
    assert q.list_chat() == []
    assert len(q.list_watchlist()) == 10


async def test_concurrent_writes_serialised(db_file):
    await asyncio.gather(*(write_tx(q.insert_snapshot, float(i)) for i in range(20)))
    assert len(q.list_snapshots("1970-01-01")) == 20
