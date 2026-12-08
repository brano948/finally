"""Watchlist list, add and remove. Shared by the REST routes and the LLM chat flow.

Rule: inside a `db.write()` block every read goes through the yielded conn and
nothing is awaited. The market source is re-synced in a `finally` after the block.
"""

from app.config import DEFAULT_USER
from app.db import Database
from app.db.database import new_id, now
from app.errors import AppError
from app.market import MarketDataSource, PriceCache
from app.market.models import PriceUpdate
from app.services.pricing import ensure_price
from app.services.tickers import normalize_ticker
from app.services.tracking import sync_tracked

LIST_SQL = "SELECT ticker FROM watchlist WHERE user_id = ? ORDER BY added_at, rowid"
LISTED_SQL = "SELECT 1 FROM watchlist WHERE user_id = ? AND ticker = ?"
VALUE_KEYS = ("price", "previous_price", "daily_change_percent", "direction", "timestamp")


def _entry(ticker: str, update: PriceUpdate | None) -> dict:
    """One list entry; the five value keys are null while the ticker is uncached."""
    if update is None:
        return {"ticker": ticker, **dict.fromkeys(VALUE_KEYS)}
    data = update.to_dict()
    return {"ticker": ticker, **{key: data[key] for key in VALUE_KEYS}}


def _listed(db: Database, ticker: str) -> bool:
    """Committed-data check, for use where no write of this call is in flight."""
    return db.query_one(LISTED_SQL, (DEFAULT_USER, ticker)) is not None


def _on_list(conn, ticker: str) -> bool:
    """Check through the write connection, for use inside the write block."""
    return conn.execute(LISTED_SQL, (DEFAULT_USER, ticker)).fetchone() is not None


def list_watchlist(db: Database, cache: PriceCache) -> list[dict]:
    """Watchlist tickers in insertion order with their latest price data."""
    rows = db.query(LIST_SQL, (DEFAULT_USER,))
    return [_entry(r["ticker"], cache.get(r["ticker"])) for r in rows]


def _duplicate(ticker: str) -> AppError:
    return AppError("duplicate_watchlist", f"{ticker} is already on the watchlist")


async def add_ticker(db: Database, cache: PriceCache, source: MarketDataSource, raw: str) -> dict:
    """Add a ticker to the watchlist and start tracking it."""
    ticker = normalize_ticker(raw)
    if _listed(db, ticker):
        raise _duplicate(ticker)
    await ensure_price(ticker, cache, source)
    try:
        async with db.write() as conn:
            if _on_list(conn, ticker):
                raise _duplicate(ticker)
            conn.execute(
                "INSERT INTO watchlist (id, user_id, ticker, added_at) VALUES (?, ?, ?, ?)",
                (new_id(), DEFAULT_USER, ticker, now()),
            )
    finally:
        await sync_tracked(db, source)
    return {"ticker": ticker}


async def remove_ticker(
    db: Database, cache: PriceCache, source: MarketDataSource, raw: str
) -> dict:
    """Remove a ticker from the watchlist; a held ticker keeps streaming.

    The cache argument keeps the call shape the same as add_ticker.
    """
    ticker = normalize_ticker(raw)
    try:
        async with db.write() as conn:
            if not _on_list(conn, ticker):
                raise AppError("not_in_watchlist", f"{ticker} is not on the watchlist")
            conn.execute(
                "DELETE FROM watchlist WHERE user_id = ? AND ticker = ?", (DEFAULT_USER, ticker)
            )
    finally:
        await sync_tracked(db, source)
    return {"ticker": ticker}
