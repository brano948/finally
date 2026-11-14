"""Watchlist service shared by REST routes and the LLM flow."""

from app.market import MarketDataSource, PriceCache
from app.services.errors import ApiError
from app.services.tracking import ensure_priced, sync_tracking
from app.services.validation import normalize_ticker
from db import queries as q
from db import write_tx


def get_watchlist(cache: PriceCache) -> list[dict]:
    """Watchlist tickers with their latest cached price fields (None if not cached)."""
    rows = []
    for ticker in q.list_watchlist():
        update = cache.get(ticker)
        rows.append(
            {
                "ticker": ticker,
                "price": update.price if update else None,
                "previous_price": update.previous_price if update else None,
                "daily_change_percent": update.daily_change_percent if update else None,
                "direction": update.direction if update else None,
            }
        )
    return rows


async def add_watchlist_ticker(
    cache: PriceCache, source: MarketDataSource, ticker: str
) -> dict:
    """Add a ticker, validating it has a price; raises duplicate_watchlist if present."""
    ticker = normalize_ticker(ticker)
    await ensure_priced(source, cache, ticker)
    added = await write_tx(q.add_watchlist, ticker)
    await sync_tracking(source)
    if not added:
        raise ApiError("duplicate_watchlist", f"{ticker} is already on the watchlist", 409)
    return {"ticker": ticker}


async def remove_watchlist_ticker(
    cache: PriceCache, source: MarketDataSource, ticker: str
) -> dict:
    """Remove a ticker; its price keeps streaming while it has a position."""
    ticker = normalize_ticker(ticker)
    removed = await write_tx(q.remove_watchlist, ticker)
    await sync_tracking(source)
    if not removed:
        raise ApiError("not_in_watchlist", f"{ticker} is not on the watchlist", 404)
    return {"ticker": ticker}
