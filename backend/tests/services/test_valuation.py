"""Valuation math with hand-calculated numbers (TEST-02, PORT-01, PORT-02)."""

import pytest

from app.services.portfolio import execute_trade, get_portfolio


async def buy(db, cache, source, ticker, quantity):
    return await execute_trade(db, cache, source, ticker, quantity, "buy")


async def sell(db, cache, source, ticker, quantity):
    return await execute_trade(db, cache, source, ticker, quantity, "sell")


def test_empty_portfolio_values_cash_only(db, cache):
    result = get_portfolio(db, cache)
    assert result["cash_balance"] == pytest.approx(10000.0)
    assert result["total_value"] == pytest.approx(10000.0)
    assert result["unrealized_pnl"] == pytest.approx(0.0)
    assert result["positions"] == []


async def test_loss_scenario_hand_calculated(db, cache, source):
    cache.update("AAPL", 100.0)
    await buy(db, cache, source, "AAPL", 10)
    cache.update("AAPL", 120.0)
    await buy(db, cache, source, "AAPL", 10)
    cache.update("AAPL", 90.0)
    await sell(db, cache, source, "AAPL", 5)

    result = get_portfolio(db, cache)
    assert result["cash_balance"] == pytest.approx(8250.0)
    assert result["total_value"] == pytest.approx(9600.0)
    assert result["unrealized_pnl"] == pytest.approx(-300.0)
    (pos,) = result["positions"]
    assert pos["quantity"] == pytest.approx(15.0)
    assert pos["avg_cost"] == pytest.approx(110.0)
    assert pos["current_price"] == pytest.approx(90.0)
    assert pos["market_value"] == pytest.approx(1350.0)
    assert pos["unrealized_pnl"] == pytest.approx(-300.0)
    assert pos["pct_change"] == pytest.approx(-0.181818, abs=1e-6)


async def test_gain_scenario_pct_positive(db, cache, source):
    cache.update("AAPL", 100.0)
    await buy(db, cache, source, "AAPL", 10)
    cache.update("AAPL", 150.0)

    result = get_portfolio(db, cache)
    assert result["total_value"] == pytest.approx(10500.0)
    assert result["unrealized_pnl"] == pytest.approx(500.0)
    assert result["positions"][0]["pct_change"] == pytest.approx(0.5)


async def test_position_without_cached_price_uses_avg_cost(db, cache, source):
    cache.update("AAPL", 100.0)
    await buy(db, cache, source, "AAPL", 10)
    cache.remove("AAPL")

    result = get_portfolio(db, cache)
    (pos,) = result["positions"]
    assert pos["current_price"] == pytest.approx(100.0)
    assert pos["market_value"] == pytest.approx(1000.0)
    assert pos["unrealized_pnl"] == pytest.approx(0.0)
    assert pos["pct_change"] == pytest.approx(0.0)
    assert result["total_value"] == pytest.approx(10000.0)


async def test_positions_listed_by_ticker(db, cache, source):
    cache.update("MSFT", 50.0)
    cache.update("AAPL", 100.0)
    await buy(db, cache, source, "MSFT", 1)
    await buy(db, cache, source, "AAPL", 1)

    tickers = [p["ticker"] for p in get_portfolio(db, cache)["positions"]]
    assert tickers == ["AAPL", "MSFT"]


async def test_fully_sold_position_absent(db, cache, source):
    cache.update("AAPL", 100.0)
    await buy(db, cache, source, "AAPL", 10)
    await sell(db, cache, source, "AAPL", 10)

    result = get_portfolio(db, cache)
    assert result["positions"] == []
    assert result["cash_balance"] == pytest.approx(10000.0)


async def test_latest_snapshot_matches_valuation(db, cache, source):
    cache.update("AAPL", 100.0)
    await buy(db, cache, source, "AAPL", 10)
    cache.update("AAPL", 120.0)
    await buy(db, cache, source, "AAPL", 10)
    cache.update("AAPL", 90.0)
    await sell(db, cache, source, "AAPL", 5)

    latest = db.query_one(
        "SELECT total_value FROM portfolio_snapshots ORDER BY recorded_at DESC LIMIT 1"
    )
    assert latest["total_value"] == pytest.approx(get_portfolio(db, cache)["total_value"], abs=0.01)
