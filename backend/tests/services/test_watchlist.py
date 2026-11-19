"""Watchlist service rules: order, null price, duplicates, tracking and re-sync."""

from unittest.mock import AsyncMock

import pytest
from urllib3.exceptions import HTTPError

from app.config import DEFAULT_TICKERS
from app.errors import AppError
from app.services.portfolio import execute_trade
from app.services.watchlist import add_ticker, list_watchlist, remove_ticker


@pytest.fixture
async def started(source):
    """The source tracking the ten default tickers."""
    await source.start(DEFAULT_TICKERS)
    return source


def tickers(db, cache) -> list[str]:
    return [e["ticker"] for e in list_watchlist(db, cache)]


async def test_list_order_is_seed_order(db, cache):
    assert tickers(db, cache) == DEFAULT_TICKERS


async def test_list_price_null_when_uncached(db, cache):
    for entry in list_watchlist(db, cache):
        for key in ("price", "previous_price", "daily_change_percent", "direction", "timestamp"):
            assert entry[key] is None


async def test_list_reports_daily_change(db, cache):
    cache.update("AAPL", 110.0, baseline=100.0)
    entries = {e["ticker"]: e for e in list_watchlist(db, cache)}
    assert entries["AAPL"]["price"] == pytest.approx(110.0)
    assert entries["AAPL"]["daily_change_percent"] == pytest.approx(10.0)
    assert entries["MSFT"]["price"] is None


async def test_add_normalises_ticker(db, cache, started):
    assert await add_ticker(db, cache, started, " pypl ") == {"ticker": "PYPL"}
    assert tickers(db, cache)[-1] == "PYPL"


async def test_add_tracks_new_ticker(db, cache, started):
    await add_ticker(db, cache, started, "PYPL")
    assert "PYPL" in started.get_tickers()
    assert cache.get_price("PYPL") == 100.0


async def test_add_duplicate_raises_duplicate_watchlist(db, cache, started):
    with pytest.raises(AppError) as exc:
        await add_ticker(db, cache, started, "AAPL")
    assert exc.value.code == "duplicate_watchlist"
    assert len(tickers(db, cache)) == 10


async def test_add_duplicate_uncached_returns_duplicate_before_provider(
    db, cache, started, monkeypatch
):
    cache.remove("AAPL")
    assert cache.get("AAPL") is None
    validate = AsyncMock(side_effect=HTTPError("provider down"))
    monkeypatch.setattr(started, "validate_ticker", validate)
    with pytest.raises(AppError) as exc:
        await add_ticker(db, cache, started, "AAPL")
    assert exc.value.code == "duplicate_watchlist"
    assert validate.await_count == 0
    assert len(tickers(db, cache)) == 10


@pytest.mark.parametrize("raw", ["AB1", "ABCDEF", ""])
async def test_add_malformed_raises_invalid_ticker(db, cache, started, raw):
    with pytest.raises(AppError) as exc:
        await add_ticker(db, cache, started, raw)
    assert exc.value.code == "invalid_ticker"
    assert len(tickers(db, cache)) == 10


async def test_add_unknown_ticker_raises_unknown_ticker(db, cache, started, monkeypatch):
    monkeypatch.setattr(started, "validate_ticker", AsyncMock(return_value=False))
    with pytest.raises(AppError) as exc:
        await add_ticker(db, cache, started, "NOPE")
    assert exc.value.code == "unknown_ticker"
    assert "NOPE" not in started.get_tickers()
    assert len(tickers(db, cache)) == 10


async def test_remove_absent_raises_not_in_watchlist(db, cache, started):
    with pytest.raises(AppError) as exc:
        await remove_ticker(db, cache, started, "PYPL")
    assert exc.value.code == "not_in_watchlist"


async def test_remove_untracks_ticker_without_position(db, cache, started):
    await remove_ticker(db, cache, started, "GOOGL")
    assert "GOOGL" not in tickers(db, cache)
    assert "GOOGL" not in started.get_tickers()
    assert cache.get("GOOGL") is None


async def test_remove_keeps_held_ticker_tracked(db, cache, started):
    cache.update("AAPL", 100.0)
    await execute_trade(db, cache, started, "AAPL", 1, "buy")
    await remove_ticker(db, cache, started, "AAPL")
    assert "AAPL" not in tickers(db, cache)
    assert db.query_one("SELECT 1 FROM positions WHERE ticker = 'AAPL'") is not None
    assert "AAPL" in started.get_tickers()
    assert cache.get_price("AAPL") == 100.0


async def test_failed_add_untracks_new_ticker(db, cache, started, monkeypatch):
    def fail():
        raise RuntimeError("insert failed")

    monkeypatch.setattr("app.services.watchlist.new_id", fail)
    with pytest.raises(RuntimeError):
        await add_ticker(db, cache, started, "PYPL")
    assert "PYPL" not in started.get_tickers()
    assert cache.get("PYPL") is None
    assert len(tickers(db, cache)) == 10
