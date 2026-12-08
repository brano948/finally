"""Make sure a ticker has a price before it is traded."""

import logging

from massive.exceptions import BadResponse
from urllib3.exceptions import HTTPError

from app.errors import AppError
from app.market import MarketDataSource, PriceCache

logger = logging.getLogger(__name__)


async def ensure_price(ticker: str, cache: PriceCache, source: MarketDataSource) -> None:
    """Validate a ticker with the source unless it already has a cached price."""
    if ticker in cache:
        return
    try:
        known = await source.validate_ticker(ticker)
    except (BadResponse, HTTPError) as exc:
        logger.warning("market data failure for %s: %s", ticker, exc)
        raise AppError("market_unavailable", "market data provider unavailable") from exc
    if not known:
        raise AppError("unknown_ticker", f"no market data for {ticker}")
