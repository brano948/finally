"""Portfolio math: trade planning and P&L."""

import asyncio
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from app.market import MarketDataSource, PriceCache
from app.services.errors import ApiError
from app.services.tracking import ensure_priced, sync_tracking
from app.services.validation import normalize_quantity, normalize_side, normalize_ticker
from db import queries as q
from db import write_tx


@dataclass(frozen=True)
class TradePlan:
    """Account state after a trade: cash and the resulting position."""

    cash: float
    quantity: float
    avg_cost: float


def plan_trade(
    side: str, quantity: float, price: float, cash: float, held_qty: float, avg_cost: float
) -> TradePlan:
    """Validate a market order and compute the resulting cash and position.

    Buys use a weighted average cost; a full sell zeroes the position.
    """
    value = quantity * price
    if side == "buy":
        if value > cash:
            raise ApiError("insufficient_cash", f"Need {value:.2f}, have {cash:.2f}")
        new_qty = round(held_qty + quantity, 4)
        new_avg = (held_qty * avg_cost + value) / new_qty
        return TradePlan(cash - value, new_qty, new_avg)
    if quantity > held_qty:
        raise ApiError("insufficient_shares", f"Selling {quantity}, holding {held_qty}")
    new_qty = round(held_qty - quantity, 4)
    return TradePlan(cash + value, new_qty, avg_cost if new_qty > 0 else 0.0)


def position_pnl(quantity: float, avg_cost: float, price: float) -> tuple[float, float]:
    """Unrealized P&L and percent change versus average cost."""
    unrealized = quantity * (price - avg_cost)
    percent = (price / avg_cost - 1) * 100 if avg_cost else 0.0
    return unrealized, percent


SNAPSHOT_WINDOW = timedelta(hours=24)
SNAPSHOT_INTERVAL = 30.0


def total_value(cache: PriceCache) -> float:
    """Cash plus positions valued at cached prices (avg cost if a price is missing)."""
    value = q.get_cash()
    for p in q.list_positions():
        value += p["quantity"] * (cache.get_price(p["ticker"]) or p["avg_cost"])
    return value


def get_portfolio(cache: PriceCache) -> dict:
    """Cash, total value, unrealized P&L and positions with P&L versus average cost."""
    positions, unrealized_total = [], 0.0
    for p in q.list_positions():
        price = cache.get_price(p["ticker"]) or p["avg_cost"]
        unrealized, percent = position_pnl(p["quantity"], p["avg_cost"], price)
        unrealized_total += unrealized
        positions.append(
            {
                "ticker": p["ticker"],
                "quantity": p["quantity"],
                "avg_cost": p["avg_cost"],
                "current_price": price,
                "unrealized_pnl": unrealized,
                "pnl_percent": percent,
            }
        )
    return {
        "cash_balance": q.get_cash(),
        "total_value": total_value(cache),
        "unrealized_pnl": unrealized_total,
        "positions": positions,
    }


def get_history() -> list[dict]:
    """Portfolio snapshots from the last 24 hours, oldest first."""
    since = (datetime.now(UTC) - SNAPSHOT_WINDOW).isoformat()
    return q.list_snapshots(since)


def _write_trade(conn, ticker, side, quantity, price, cache) -> None:
    """One transaction: re-read state, plan, apply the trade, record a snapshot."""
    held = q.get_position(ticker) or {"quantity": 0.0, "avg_cost": 0.0}
    plan = plan_trade(side, quantity, price, q.get_cash(), held["quantity"], held["avg_cost"])
    new_position = (plan.quantity, plan.avg_cost) if plan.quantity > 0 else None
    q.apply_trade(conn, ticker, side, quantity, price, plan.cash, new_position)
    positions = {p["ticker"]: p for p in q.list_positions()}
    positions.pop(ticker, None)
    value = plan.cash + sum(
        p["quantity"] * (cache.get_price(t) or p["avg_cost"]) for t, p in positions.items()
    )
    value += plan.quantity * price
    q.insert_snapshot(conn, value)


async def execute_trade(
    cache: PriceCache, source: MarketDataSource, ticker: str, side: str, quantity: float
) -> dict:
    """Validate and fill a market order at the cached price; shared by REST and LLM."""
    ticker, side, quantity = normalize_ticker(ticker), normalize_side(side), normalize_quantity(quantity)
    await ensure_priced(source, cache, ticker)
    price = cache.get_price(ticker)
    try:
        await write_tx(_write_trade, ticker, side, quantity, price, cache)
    finally:
        await sync_tracking(source)
    return {"ticker": ticker, "side": side, "quantity": quantity, "price": price}


async def snapshot_loop(cache: PriceCache) -> None:
    """Record a portfolio snapshot every SNAPSHOT_INTERVAL seconds."""
    while True:
        await asyncio.sleep(SNAPSHOT_INTERVAL)
        value = total_value(cache)
        await write_tx(q.insert_snapshot, value)


async def reset(source: MarketDataSource) -> None:
    """Return the account to its initial state and re-sync market tracking."""
    await write_tx(q.reset_all)
    await sync_tracking(source)
