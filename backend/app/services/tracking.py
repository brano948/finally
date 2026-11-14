"""Tracked-set rule: the market source follows watchlist union open positions."""

from massive.exceptions import BadResponse

from app.market import MarketDataSource, PriceCache
from app.services.errors import ApiError
from db import queries as q


def tracked_tickers() -> list[str]:
    """Watchlist tickers plus open-position tickers, watchlist order first."""
    tickers = q.list_watchlist()
    tickers += [p["ticker"] for p in q.list_positions() if p["ticker"] not in tickers]
    return tickers


async def sync_tracking(source: MarketDataSource) -> None:
    """Make the source track exactly the wanted set; remove only tickers on neither list."""
    wanted = set(tracked_tickers())
    current = set(source.get_tickers())
    for ticker in wanted - current:
        await source.add_ticker(ticker)
    for ticker in current - wanted:
        await source.remove_ticker(ticker)


async def ensure_priced(source: MarketDataSource, cache: PriceCache, ticker: str) -> None:
    """Make sure the ticker has a cached price, else raise unknown_ticker (404) or 502."""
    if cache.get_price(ticker) is not None:
        return
    try:
        known = await source.validate_ticker(ticker)
    except BadResponse as exc:
        raise ApiError("market_data_unavailable", f"Market data error: {exc}", 502) from exc
    if not known:
        raise ApiError("unknown_ticker", f"No price available for {ticker}", 404)
