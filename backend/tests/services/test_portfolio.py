"""Trade rules and valuation with hand-calculated numbers (TEST-02)."""

import asyncio

import pytest

from app.errors import AppError
from app.services import portfolio
from app.services.portfolio import execute_trade, get_portfolio


async def trade(db, cache, source, side, quantity, ticker="AAPL"):
    return await execute_trade(db, cache, source, ticker, quantity, side)


def rows(db, sql):
    return db.query(sql)


def snapshot_count(db) -> int:
    return db.query_one("SELECT COUNT(*) FROM portfolio_snapshots")[0]


def trade_count(db) -> int:
    return db.query_one("SELECT COUNT(*) FROM trades")[0]


def cash(db) -> float:
    return db.query_one("SELECT cash_balance FROM users_profile")[0]


def position(db, ticker="AAPL"):
    return db.query_one(
        "SELECT quantity, avg_cost FROM positions WHERE ticker = ?", (ticker,)
    )


async def test_buy_debits_cash_and_creates_position(db, cache, source):
    cache.update("AAPL", 100.0)
    await trade(db, cache, source, "buy", 10)
    assert cash(db) == pytest.approx(9000.0)
    pos = position(db)
    assert pos["quantity"] == pytest.approx(10.0)
    assert pos["avg_cost"] == pytest.approx(100.0)


async def test_weighted_average_on_second_buy(db, cache, source):
    cache.update("AAPL", 100.0)
    await trade(db, cache, source, "buy", 10)
    cache.update("AAPL", 120.0)
    await trade(db, cache, source, "buy", 10)
    assert cash(db) == pytest.approx(7800.0)
    pos = position(db)
    assert pos["quantity"] == pytest.approx(20.0)
    assert pos["avg_cost"] == pytest.approx(110.0)


async def test_buy_at_same_price_keeps_avg_cost(db, cache, source):
    cache.update("AAPL", 100.0)
    await trade(db, cache, source, "buy", 10)
    await trade(db, cache, source, "buy", 10)
    pos = position(db)
    assert pos["quantity"] == pytest.approx(20.0)
    assert pos["avg_cost"] == pytest.approx(100.0)


async def test_partial_sell_keeps_avg_cost(db, cache, source):
    cache.update("AAPL", 100.0)
    await trade(db, cache, source, "buy", 10)
    cache.update("AAPL", 120.0)
    await trade(db, cache, source, "buy", 10)
    cache.update("AAPL", 90.0)
    await trade(db, cache, source, "sell", 5)
    assert cash(db) == pytest.approx(8250.0)
    pos = position(db)
    assert pos["quantity"] == pytest.approx(15.0)
    assert pos["avg_cost"] == pytest.approx(110.0)


async def test_full_sell_deletes_position(db, cache, source):
    cache.update("AAPL", 100.0)
    await trade(db, cache, source, "buy", 10)
    await trade(db, cache, source, "sell", 10)
    assert rows(db, "SELECT id FROM positions") == []


async def test_full_sell_after_fractional_buys_deletes_row(db, cache, source):
    cache.update("AAPL", 100.0)
    await trade(db, cache, source, "buy", 0.1)
    await trade(db, cache, source, "buy", 0.2)
    await trade(db, cache, source, "sell", 0.3)
    assert rows(db, "SELECT id FROM positions") == []


async def test_buy_exact_cash_succeeds_and_one_step_over_fails(db, cache, source):
    cache.update("AAPL", 100.0)
    await trade(db, cache, source, "buy", 100)
    assert cash(db) == pytest.approx(0.0)
    with pytest.raises(AppError) as exc:
        await trade(db, cache, source, "buy", 0.0001)
    assert exc.value.code == "insufficient_cash"


async def test_insufficient_cash_leaves_state_unchanged(db, cache, source):
    cache.update("AAPL", 100.0)
    before_snapshots = snapshot_count(db)
    with pytest.raises(AppError) as exc:
        await trade(db, cache, source, "buy", 101)
    assert exc.value.code == "insufficient_cash"
    assert cash(db) == pytest.approx(10000.0)
    assert rows(db, "SELECT id FROM positions") == []
    assert trade_count(db) == 0
    assert snapshot_count(db) == before_snapshots


async def test_trade_insert_failure_rolls_back_cash_and_position(db, cache, source, monkeypatch):
    cache.update("AAPL", 100.0)
    before_snapshots = snapshot_count(db)

    def boom(*args, **kwargs):
        raise RuntimeError("insert boom")

    monkeypatch.setattr(portfolio, "insert_trade", boom)
    with pytest.raises(RuntimeError, match="insert boom"):
        await trade(db, cache, source, "buy", 10)
    assert cash(db) == pytest.approx(10000.0)
    assert rows(db, "SELECT id FROM positions") == []
    assert trade_count(db) == 0
    assert snapshot_count(db) == before_snapshots


async def test_oversell_rejected(db, cache, source):
    cache.update("AAPL", 100.0)
    await trade(db, cache, source, "buy", 10)
    with pytest.raises(AppError) as exc:
        await trade(db, cache, source, "sell", 10.0001)
    assert exc.value.code == "insufficient_shares"
    assert position(db)["quantity"] == pytest.approx(10.0)


async def test_sell_without_position_rejected(db, cache, source):
    cache.update("AAPL", 100.0)
    with pytest.raises(AppError) as exc:
        await trade(db, cache, source, "sell", 1)
    assert exc.value.code == "insufficient_shares"
    assert trade_count(db) == 0


async def test_unknown_side_rejected(db, cache, source):
    cache.update("AAPL", 100.0)
    with pytest.raises(AppError) as exc:
        await trade(db, cache, source, "hold", 1)
    assert exc.value.code == "invalid_request"
    assert trade_count(db) == 0
    assert rows(db, "SELECT id FROM positions") == []


async def test_trade_rows_recorded(db, cache, source):
    cache.update("AAPL", 100.0)
    await trade(db, cache, source, "buy", 10)
    cache.update("AAPL", 110.0)
    await trade(db, cache, source, "sell", 4)
    recorded = rows(db, "SELECT side, quantity, price FROM trades ORDER BY executed_at")
    assert [(r["side"], r["quantity"], r["price"]) for r in recorded] == [
        ("buy", 10.0, 100.0),
        ("sell", 4.0, 110.0),
    ]


async def test_fill_price_is_cache_price(db, cache, source):
    cache.update("AAPL", 123.45)
    result = await trade(db, cache, source, "buy", 1)
    assert result["price"] == pytest.approx(123.45)
    stored = rows(db, "SELECT price FROM trades")[0]["price"]
    assert stored == pytest.approx(123.45)


async def test_quantity_stored_rounded_to_4dp(db, cache, source):
    cache.update("AAPL", 100.0)
    await trade(db, cache, source, "buy", 1.23456)
    assert position(db)["quantity"] == pytest.approx(1.2346)


async def test_repeated_buy_creates_new_trade_rows(db, cache, source):
    """Assumption A9: each accepted trade executes; there is no idempotency key."""
    cache.update("AAPL", 100.0)
    await trade(db, cache, source, "buy", 1)
    await trade(db, cache, source, "buy", 1)
    assert trade_count(db) == 2
    assert position(db)["quantity"] == pytest.approx(2.0)


async def test_concurrent_buys_cannot_overspend(db, cache, source):
    """Behaviour test: exactly one of two buys that need all cash fills."""
    cache.update("AAPL", 600.0)
    results = await asyncio.gather(
        trade(db, cache, source, "buy", 10),
        trade(db, cache, source, "buy", 10),
        return_exceptions=True,
    )
    errors = [r for r in results if isinstance(r, AppError)]
    fills = [r for r in results if isinstance(r, dict)]
    assert len(errors) == 1 and errors[0].code == "insufficient_cash"
    assert len(fills) == 1
    assert cash(db) == pytest.approx(4000.0)


async def test_rejected_trade_writes_no_snapshot(db, cache, source):
    cache.update("AAPL", 100.0)
    before = snapshot_count(db)
    with pytest.raises(AppError):
        await trade(db, cache, source, "buy", 101)
    assert snapshot_count(db) == before


async def test_snapshot_after_trade_includes_trade(db, cache, source):
    cache.update("AAPL", 100.0)
    await trade(db, cache, source, "buy", 10)
    latest = db.query_one(
        "SELECT total_value FROM portfolio_snapshots ORDER BY recorded_at DESC LIMIT 1"
    )
    assert latest["total_value"] == pytest.approx(10000.0)


async def test_snapshot_failure_rolls_back_trade(db, cache, source, monkeypatch):
    """WR-01: the trade and its snapshot commit or roll back together."""
    cache.update("AAPL", 100.0)

    def boom(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(portfolio, "insert_snapshot", boom)
    with pytest.raises(RuntimeError, match="boom"):
        await trade(db, cache, source, "buy", 10)
    assert cash(db) == pytest.approx(10000.0)
    assert trade_count(db) == 0
    assert snapshot_count(db) == 0
    assert position(db) is None


async def test_unpriced_other_holding_trade_succeeds_without_snapshot(
    db, cache, source, caplog
):
    """A held ticker with no price skips the snapshot but never fails a valid trade."""
    await source.start(["MSFT"])
    cache.remove("MSFT")
    async with db.write() as conn:
        conn.execute(
            "INSERT INTO positions (id, user_id, ticker, quantity, avg_cost, updated_at) "
            "VALUES ('pos-msft', 'default', 'MSFT', 5.0, 100.0, '2026-01-01T00:00:00+00:00')"
        )
    cache.update("AAPL", 100.0)
    caplog.set_level("WARNING")
    await trade(db, cache, source, "buy", 10)
    assert cash(db) == pytest.approx(9000.0)
    assert trade_count(db) == 1
    assert snapshot_count(db) == 0
    assert "snapshot skipped" in caplog.text


async def test_zero_cached_price_rejected_without_state_change(db, cache, source):
    """WR-03: a fill at a zero cached price is rejected before any write."""
    cache.update("AAPL", 0.0)
    with pytest.raises(AppError) as exc:
        await trade(db, cache, source, "buy", 10)
    assert exc.value.code == "market_unavailable"
    assert cash(db) == pytest.approx(10000.0)
    assert trade_count(db) == 0
    assert position(db) is None


async def test_sync_tracked_drops_fully_sold_offwatchlist_ticker(db, cache, source):
    await trade(db, cache, source, "buy", 1, ticker="PYPL")
    assert "PYPL" in source.get_tickers()
    await trade(db, cache, source, "sell", 1, ticker="PYPL")
    assert "PYPL" not in source.get_tickers()


async def test_rejected_new_ticker_is_untracked(db, cache, source):
    with pytest.raises(AppError) as exc:
        await trade(db, cache, source, "buy", 1_000_000, ticker="PYPL")
    assert exc.value.code == "insufficient_cash"
    assert "PYPL" not in source.get_tickers()


async def test_injection_string_rejected_before_sql(db, cache, source):
    cache.update("AAPL", 100.0)
    before = trade_count(db)
    with pytest.raises(AppError) as exc:
        await trade(db, cache, source, "buy", 1, ticker="A';DROP TABLE trades;--")
    assert exc.value.code == "invalid_ticker"
    assert trade_count(db) == before
    assert cash(db) == pytest.approx(10000.0)


async def test_get_portfolio_loss_after_sell_at_90(db, cache, source):
    """Hand-calculated loss scenario feeding the PORT-02 numbers."""
    cache.update("AAPL", 100.0)
    await trade(db, cache, source, "buy", 10)
    cache.update("AAPL", 120.0)
    await trade(db, cache, source, "buy", 10)
    cache.update("AAPL", 90.0)
    await trade(db, cache, source, "sell", 5)
    result = get_portfolio(db, cache)
    assert result["cash_balance"] == pytest.approx(8250.0)
    assert result["unrealized_pnl"] == pytest.approx(-300.0)
    assert result["total_value"] == pytest.approx(9600.0)
    assert result["positions"][0]["pct_change"] == pytest.approx(-0.181818)
