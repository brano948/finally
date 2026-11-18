"""Query for the union of watchlist and open-position tickers."""

from app.config import DEFAULT_USER
from app.db import Database


def wanted_tickers(db: Database) -> set[str]:
    """Tickers on the watchlist or held as a position."""
    rows = db.query(
        "SELECT ticker FROM watchlist WHERE user_id = ? "
        "UNION SELECT ticker FROM positions WHERE user_id = ?",
        (DEFAULT_USER, DEFAULT_USER),
    )
    return {r["ticker"] for r in rows}
