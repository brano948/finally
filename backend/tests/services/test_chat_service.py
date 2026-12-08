"""Chat service rules: per-action capture, storage order, context window and the chat lock."""

import asyncio
import json

import pytest

from app.config import DEFAULT_TICKERS, DEFAULT_USER
from app.db.database import new_id
from app.llm.schema import LlmReply, TradeIn, WatchChangeIn
from app.services.chat import (
    build_context,
    handle,
    list_history,
    recent_history,
    run_actions,
    store,
)
from app.services.portfolio import get_portfolio


@pytest.fixture
async def started(source):
    """The source tracking the ten default tickers."""
    await source.start(DEFAULT_TICKERS)
    return source


def buy(ticker: str, quantity: float) -> TradeIn:
    return TradeIn(ticker=ticker, side="buy", quantity=quantity)


def change(ticker: str, action: str) -> WatchChangeIn:
    return WatchChangeIn(ticker=ticker, action=action)


def held(db, cache) -> dict:
    return {p["ticker"]: p["quantity"] for p in get_portfolio(db, cache)["positions"]}


async def insert_message(db, role: str, content: str, created_at: str) -> None:
    async with db.write() as conn:
        conn.execute(
            "INSERT INTO chat_messages (id, user_id, role, content, actions, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (new_id(), DEFAULT_USER, role, content, None, created_at),
        )


def chat_count(db) -> int:
    return db.query_one("SELECT COUNT(*) FROM chat_messages")[0]


async def test_failed_trade_does_not_stop_earlier_executed_trade(db, cache, started):
    reply = LlmReply(message="m", trades=[buy("AAPL", 1), buy("MSFT", 1000000)])
    actions = await run_actions(db, cache, started, reply)
    first, second = actions["trades"]
    assert (first["status"], first["error"]) == ("executed", None)
    assert second["status"] == "failed"
    assert "cash" in second["error"]
    assert held(db, cache) == {"AAPL": 1}


async def test_identical_trades_are_both_attempted(db, cache, started):
    reply = LlmReply(message="m", trades=[buy("AAPL", 1), buy("AAPL", 1)])
    actions = await run_actions(db, cache, started, reply)
    assert [t["status"] for t in actions["trades"]] == ["executed", "executed"]
    assert held(db, cache) == {"AAPL": 2}


async def test_duplicate_add_fails_and_later_add_runs(db, cache, started):
    reply = LlmReply(message="m", watchlist_changes=[change("AAPL", "add"), change("PYPL", "add")])
    actions = await run_actions(db, cache, started, reply)
    first, second = actions["watchlist_changes"]
    assert first["status"] == "failed"
    assert "already on the watchlist" in first["error"]
    assert (second["ticker"], second["status"], second["error"]) == ("PYPL", "executed", None)


async def test_remove_missing_ticker_is_failed(db, cache, started):
    reply = LlmReply(message="m", watchlist_changes=[change("PYPL", "remove")])
    actions = await run_actions(db, cache, started, reply)
    entry = actions["watchlist_changes"][0]
    assert entry["status"] == "failed"
    assert "not on the watchlist" in entry["error"]


async def test_build_context_holds_portfolio_and_watchlist(db, cache, started):
    context = json.loads(build_context(db, cache))
    for key in ("cash_balance", "total_value", "unrealized_pnl", "positions", "watchlist"):
        assert key in context
    assert [w["ticker"] for w in context["watchlist"]] == DEFAULT_TICKERS
    assert context["watchlist"][0]["price"] == cache.get_price("AAPL")


async def test_recent_history_returns_last_20_oldest_first(db):
    for i in range(21):
        await insert_message(db, "user", f"m{i}", f"2026-01-01T00:00:{i:02d}+00:00")
    history = recent_history(db)
    assert len(history) == 20
    assert history[0]["content"] == "m1"
    assert history[-1]["content"] == "m20"


async def test_store_puts_user_row_before_assistant_row(db):
    await store(db, "hello", "hi there", {"trades": [], "watchlist_changes": []})
    rows = list_history(db)
    assert [r["role"] for r in rows] == ["user", "assistant"]
    assert rows[0]["actions"] is None
    assert rows[1]["actions"] == {"trades": [], "watchlist_changes": []}


async def test_list_history_breaks_equal_timestamps_by_insertion(db):
    stamp = "2026-01-01T00:00:00+00:00"
    await insert_message(db, "user", "q", stamp)
    await insert_message(db, "assistant", "a", stamp)
    assert [r["role"] for r in list_history(db)] == ["user", "assistant"]


async def test_handle_waits_for_the_chat_lock(db, cache, started, monkeypatch):
    monkeypatch.setenv("LLM_MOCK", "true")
    lock = asyncio.Lock()
    await lock.acquire()
    task = asyncio.create_task(handle(db, cache, started, "buy", lock))
    for _ in range(5):
        await asyncio.sleep(0)
    assert chat_count(db) == 0
    lock.release()
    await task
    assert chat_count(db) == 2


async def test_reset_route_waits_for_the_chat_lock(db, cache, started):
    from types import SimpleNamespace

    from app.routes.portfolio import post_reset

    lock = asyncio.Lock()
    state = SimpleNamespace(db=db, source=started, chat_lock=lock)
    request = SimpleNamespace(app=SimpleNamespace(state=state))
    await lock.acquire()
    task = asyncio.create_task(post_reset(request))
    for _ in range(5):
        await asyncio.sleep(0)
    assert not task.done()
    lock.release()
    await task
