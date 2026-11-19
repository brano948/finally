"""Reset service rules: clears, chat history, cash, watchlist tracking and rollback."""

import pytest

from app.config import DEFAULT_TICKERS, DEFAULT_USER
from app.db.database import new_id, now
from app.services.portfolio import execute_trade
from app.services.reset import reset_portfolio
from app.services.tracking import wanted_tickers
from app.services.watchlist import add_ticker, list_watchlist, remove_ticker


@pytest.fixture
async def started(source):
    """The source tracking the ten default tickers."""
    await source.start(DEFAULT_TICKERS)
    return source


def count(db, table: str) -> int:
    row = db.query_one(f"SELECT COUNT(*) AS n FROM {table} WHERE user_id = ?", (DEFAULT_USER,))
    return row["n"]


async def insert_chat_row(db) -> None:
    async with db.write() as conn:
        conn.execute(
            "INSERT INTO chat_messages (id, user_id, role, content, actions, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (new_id(), DEFAULT_USER, "user", "hi", None, now()),
        )


async def insert_snapshot(db) -> None:
    async with db.write() as conn:
        conn.execute(
            "INSERT INTO portfolio_snapshots (id, user_id, total_value, recorded_at) "
            "VALUES (?, ?, ?, ?)",
            (new_id(), DEFAULT_USER, 10000.0, now()),
        )


def cash(db) -> float:
    return db.query_one("SELECT cash_balance FROM users_profile WHERE id = ?", (DEFAULT_USER,))[
        "cash_balance"
    ]


def tickers(db, cache) -> list[str]:
    return [e["ticker"] for e in list_watchlist(db, cache)]


async def test_reset_clears_positions_and_trades(db, cache, started):
    cache.update("AAPL", 100.0)
    await execute_trade(db, cache, started, "AAPL", 1, "buy")
    assert count(db, "positions") == 1
    assert count(db, "trades") == 1

    await reset_portfolio(db, started)

    assert count(db, "positions") == 0
    assert count(db, "trades") == 0


async def test_reset_clears_snapshots_without_recording_one(db, cache, started):
    await insert_snapshot(db)
    await insert_snapshot(db)
    assert count(db, "portfolio_snapshots") == 2

    await reset_portfolio(db, started)

    assert count(db, "portfolio_snapshots") == 0


async def test_reset_clears_chat_history(db, cache, started):
    await insert_chat_row(db)
    assert count(db, "chat_messages") == 1

    await reset_portfolio(db, started)

    assert count(db, "chat_messages") == 0


async def test_reset_sets_cash_to_starting_cash(db, cache, started):
    cache.update("AAPL", 100.0)
    await execute_trade(db, cache, started, "AAPL", 1, "buy")
    assert cash(db) == pytest.approx(9900.0)

    result = await reset_portfolio(db, started)

    assert result == {"cash_balance": 10000.0}
    assert cash(db) == 10000.0


async def test_reset_restores_watchlist_and_tracking(db, cache, started):
    await remove_ticker(db, cache, started, "GOOGL")
    await add_ticker(db, cache, started, "PYPL")
    cache.update("PYPL", 100.0)
    await execute_trade(db, cache, started, "PYPL", 2, "buy")

    await reset_portfolio(db, started)

    assert tickers(db, cache) == DEFAULT_TICKERS
    assert set(started.get_tickers()) == set(DEFAULT_TICKERS)
    assert cache.get("PYPL") is None
    assert cache.get("GOOGL") is not None


async def test_reset_rolls_back_when_seed_fails(db, cache, started, monkeypatch):
    cache.update("AAPL", 100.0)
    await execute_trade(db, cache, started, "AAPL", 1, "buy")
    await insert_chat_row(db)
    await remove_ticker(db, cache, started, "GOOGL")
    await add_ticker(db, cache, started, "PYPL")
    before = (tickers(db, cache), cash(db), count(db, "positions"), count(db, "trades"))
    before_chat = count(db, "chat_messages")

    def fail() -> None:
        raise RuntimeError("seed failed")

    monkeypatch.setattr(db, "seed_watchlist", fail)
    with pytest.raises(RuntimeError, match="seed failed"):
        await reset_portfolio(db, started)

    after = (tickers(db, cache), cash(db), count(db, "positions"), count(db, "trades"))
    assert after == before
    assert count(db, "chat_messages") == before_chat
    assert set(started.get_tickers()) == wanted_tickers(db)
