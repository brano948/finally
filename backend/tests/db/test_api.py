"""Tests for the convenience API."""

import pytest

import db


async def test_buy_weighted_avg_and_sell_all(db_file):
    await db.apply_trade("AAPL", "buy", 10, 100.0)
    await db.apply_trade("AAPL", "buy", 10, 200.0)
    pos = db.get_position("AAPL")
    assert (pos["quantity"], pos["avg_cost"]) == (20, 150.0)
    assert db.get_cash() == 10000.0 - 3000.0
    await db.apply_trade("AAPL", "sell", 20, 150.0)
    assert db.get_position("AAPL") is None
    assert db.get_cash() == 10000.0


async def test_insufficient_cash_and_shares_leave_state_unchanged(db_file):
    with pytest.raises(ValueError, match="insufficient_cash"):
        await db.apply_trade("AAPL", "buy", 1000, 100.0)
    with pytest.raises(ValueError, match="insufficient_shares"):
        await db.apply_trade("AAPL", "sell", 1, 100.0)
    assert db.get_cash() == 10000.0
    assert db.get_positions() == []


async def test_tracked_tickers_includes_position_off_watchlist(db_file):
    await db.apply_trade("AAPL", "buy", 1, 100.0)
    await db.remove_watchlist("AAPL")
    assert "AAPL" in db.tracked_tickers()
    assert len(db.tracked_tickers()) == 10
