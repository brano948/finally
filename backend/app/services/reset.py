"""Return the account to its starting state. Shared by the REST route and the chat flow.

Rule: the whole reset is one `db.write()` block with no await and no read inside;
the market source is re-synced in a `finally` after the block commits or rolls back.
"""

from app.config import DEFAULT_USER, STARTING_CASH
from app.db import Database
from app.market import MarketDataSource
from app.services.tracking import sync_tracked

CLEARED = ("positions", "trades", "portfolio_snapshots", "chat_messages", "watchlist")


async def reset_portfolio(db: Database, source: MarketDataSource) -> dict:
    """Clear the user's data, restore starting cash and the default watchlist."""
    try:
        async with db.write() as conn:
            for table in CLEARED:
                conn.execute(f"DELETE FROM {table} WHERE user_id = ?", (DEFAULT_USER,))
            conn.execute(
                "UPDATE users_profile SET cash_balance = ? WHERE id = ?",
                (STARTING_CASH, DEFAULT_USER),
            )
            db.seed_watchlist()
    finally:
        await sync_tracked(db, source)
    return {"cash_balance": STARTING_CASH}
