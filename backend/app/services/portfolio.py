"""Trade execution, portfolio valuation and snapshots.

Rule: inside a `db.write()` block every read goes through the yielded conn,
and in each apply function all reads run before any write.
"""

import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from app.config import DEFAULT_USER
from app.db import Database
from app.db.database import new_id, now
from app.errors import AppError
from app.market import MarketDataSource, PriceCache
from app.services.pricing import ensure_price
from app.services.tickers import normalize_quantity, normalize_ticker
from app.services.tracking import sync_tracked

logger = logging.getLogger(__name__)

SIDES = ("buy", "sell")
EPSILON = 1e-6

POSITIONS_SQL = (
    "SELECT ticker, quantity, avg_cost FROM positions WHERE user_id = ? ORDER BY ticker"
)
CASH_SQL = "SELECT cash_balance FROM users_profile WHERE id = ?"
POSITION_SQL = "SELECT id, quantity, avg_cost FROM positions WHERE user_id = ? AND ticker = ?"


async def execute_trade(
    db: Database,
    cache: PriceCache,
    source: MarketDataSource,
    ticker: str,
    quantity: float,
    side: str,
) -> dict:
    """Fill a market order at the cache price. Shared by the REST route and the LLM."""
    ticker = normalize_ticker(ticker)
    quantity = normalize_quantity(quantity)
    if side not in SIDES:
        raise AppError("invalid_request", f"side must be 'buy' or 'sell', got '{side}'")
    await ensure_price(ticker, cache, source)
    try:
        async with db.write() as conn:
            price = cache.get_price(ticker)
            if price is None or price <= 0:
                raise AppError("market_unavailable", f"no price for {ticker}, retry")
            (apply_buy if side == "buy" else apply_sell)(conn, ticker, quantity, price)
            trade = insert_trade(conn, ticker, side, quantity, price)
            insert_snapshot(conn, cache)
    finally:
        await sync_tracked(db, source)
    return trade


def apply_buy(conn, ticker: str, quantity: float, price: float) -> None:
    """Debit cash and add to the position with a weighted average cost."""
    cost = quantity * price
    cash = conn.execute(CASH_SQL, (DEFAULT_USER,)).fetchone()[0]
    pos = conn.execute(POSITION_SQL, (DEFAULT_USER, ticker)).fetchone()
    if cost > cash + EPSILON:
        raise AppError(
            "insufficient_cash",
            f"buying {quantity} {ticker} costs ${cost:.2f}, cash is ${cash:.2f}",
        )
    conn.execute(
        "UPDATE users_profile SET cash_balance = ? WHERE id = ?", (cash - cost, DEFAULT_USER)
    )
    if pos:
        total = round(pos["quantity"] + quantity, 4)
        avg = (pos["quantity"] * pos["avg_cost"] + cost) / total
        conn.execute(
            "UPDATE positions SET quantity = ?, avg_cost = ?, updated_at = ? WHERE id = ?",
            (total, avg, now(), pos["id"]),
        )
    else:
        conn.execute(
            "INSERT INTO positions (id, user_id, ticker, quantity, avg_cost, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (new_id(), DEFAULT_USER, ticker, quantity, price, now()),
        )


def apply_sell(conn, ticker: str, quantity: float, price: float) -> None:
    """Credit cash and reduce the position; a full sell deletes the row."""
    pos = conn.execute(POSITION_SQL, (DEFAULT_USER, ticker)).fetchone()
    held = pos["quantity"] if pos else 0.0
    if quantity > held:
        raise AppError("insufficient_shares", f"cannot sell {quantity} {ticker}, you hold {held}")
    remaining = round(held - quantity, 4)
    conn.execute(
        "UPDATE users_profile SET cash_balance = cash_balance + ? WHERE id = ?",
        (quantity * price, DEFAULT_USER),
    )
    if remaining == 0:
        conn.execute("DELETE FROM positions WHERE id = ?", (pos["id"],))
    else:
        conn.execute(
            "UPDATE positions SET quantity = ?, updated_at = ? WHERE id = ?",
            (remaining, now(), pos["id"]),
        )


def insert_trade(conn, ticker: str, side: str, quantity: float, price: float) -> dict:
    """Append one row to the trades log and return it as a dict."""
    trade = {
        "id": new_id(),
        "ticker": ticker,
        "side": side,
        "quantity": quantity,
        "price": price,
        "executed_at": now(),
    }
    conn.execute(
        "INSERT INTO trades (id, user_id, ticker, side, quantity, price, executed_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            trade["id"], DEFAULT_USER, ticker, side, quantity, price, trade["executed_at"],
        ),
    )
    return trade


def value_position(row, cache: PriceCache) -> dict:
    """Value one position at the cache price; raise AppError when the cache has none."""
    price = cache.get_price(row["ticker"])
    if price is None:
        raise AppError("market_unavailable", f"no price for {row['ticker']}, retry")
    value = row["quantity"] * price
    return {
        "ticker": row["ticker"],
        "quantity": row["quantity"],
        "avg_cost": row["avg_cost"],
        "current_price": price,
        "market_value": value,
        "unrealized_pnl": value - row["quantity"] * row["avg_cost"],
        "pct_change": (price - row["avg_cost"]) / row["avg_cost"],
    }


def total_unrounded(cache: PriceCache, fetch: Callable[[str, tuple], list]) -> float:
    """Cash plus positions at cache prices; the only valuation code."""
    cash = fetch(CASH_SQL, (DEFAULT_USER,))[0][0]
    positions = [value_position(r, cache) for r in fetch(POSITIONS_SQL, (DEFAULT_USER,))]
    return cash + sum(p["market_value"] for p in positions)


def get_portfolio(db: Database, cache: PriceCache) -> dict:
    """Cash, total value, unrealized P&L and positions from committed data."""
    positions = [value_position(r, cache) for r in db.query(POSITIONS_SQL, (DEFAULT_USER,))]
    cash = db.query_one(CASH_SQL, (DEFAULT_USER,))[0]
    for p in positions:
        p["pct_change"] = round(p["pct_change"], 6)
    return {
        "cash_balance": round(cash, 2),
        "total_value": round(total_unrounded(cache, db.query), 2),
        "unrealized_pnl": round(sum(p["unrealized_pnl"] for p in positions), 2),
        "positions": positions,
    }


def get_history(db: Database) -> list[dict]:
    """Snapshots from the last 24 hours, oldest first.

    The string comparison is valid because every recorded_at comes from now(), which emits a UTC offset.
    """
    since = (datetime.now(UTC) - timedelta(hours=24)).isoformat()
    rows = db.query(
        "SELECT total_value, recorded_at FROM portfolio_snapshots "
        "WHERE user_id = ? AND recorded_at >= ? ORDER BY recorded_at ASC",
        (DEFAULT_USER, since),
    )
    return [dict(r) for r in rows]


def unpriced_tickers(cache: PriceCache, fetch: Callable[[str, tuple], list]) -> list[str]:
    """Held tickers that have no cached price."""
    rows = fetch(POSITIONS_SQL, (DEFAULT_USER,))
    return [r["ticker"] for r in rows if cache.get_price(r["ticker"]) is None]


def insert_snapshot(conn, cache: PriceCache) -> None:
    """Insert one snapshot row, or log and skip while a held ticker is unpriced."""

    def fetch(sql, params):
        return conn.execute(sql, params).fetchall()

    missing = unpriced_tickers(cache, fetch)
    if missing:
        logger.warning("snapshot skipped, no price for held tickers: %s", ", ".join(missing))
        return
    conn.execute(
        "INSERT INTO portfolio_snapshots (id, user_id, total_value, recorded_at) "
        "VALUES (?, ?, ?, ?)",
        (new_id(), DEFAULT_USER, total_unrounded(cache, fetch), now()),
    )


async def record_snapshot(db: Database, cache: PriceCache) -> None:
    """Write one portfolio_snapshots row inside the write block."""
    async with db.write() as conn:
        insert_snapshot(conn, cache)
