"""SQLite persistence: schema, startup init, data access and the write lock."""

from db.api import (
    add_chat_message,
    add_watchlist,
    apply_trade,
    get_cash,
    get_chat_history,
    get_position,
    get_positions,
    get_snapshots,
    get_watchlist,
    record_snapshot,
    remove_watchlist,
    reset_all,
    tracked_tickers,
)
from db.connection import DEFAULT_USER, WRITE_LOCK, db_path, write_tx
from db.init import init_db

__all__ = [
    "DEFAULT_USER",
    "WRITE_LOCK",
    "add_chat_message",
    "add_watchlist",
    "apply_trade",
    "db_path",
    "get_cash",
    "get_chat_history",
    "get_position",
    "get_positions",
    "get_snapshots",
    "get_watchlist",
    "init_db",
    "record_snapshot",
    "remove_watchlist",
    "reset_all",
    "tracked_tickers",
    "write_tx",
]
