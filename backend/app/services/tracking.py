"""Keep the market source on the watchlist plus open positions."""

from app.config import DEFAULT_USER
from app.db import Database
from app.market import MarketDataSource


def wanted_tickers(db: Database) -> set[str]:
    """Tickers on the watchlist or held as a position."""
    rows = db.query(
        "SELECT ticker FROM watchlist WHERE user_id = ? "
        "UNION SELECT ticker FROM positions WHERE user_id = ?",
        (DEFAULT_USER, DEFAULT_USER),
    )
    return {r["ticker"] for r in rows}


async def sync_tracked(db: Database, source: MarketDataSource) -> None:
    """Add wanted tickers the source lacks and drop tracked tickers nobody wants."""
    wanted = wanted_tickers(db)
    tracked = set(source.get_tickers())
    for ticker in sorted(wanted - tracked):
        await source.add_ticker(ticker)
    for ticker in sorted(tracked - wanted):
        await source.remove_ticker(ticker)
