"""Startup initialisation: create tables if missing and seed default data."""

import sqlite3
from contextlib import closing
from pathlib import Path

from db.connection import DEFAULT_USER, connect, db_path, new_id, now_iso

SCHEMA_FILE = Path(__file__).with_name("schema.sql")
STARTING_CASH = 10000.0
DEFAULT_TICKERS = ["AAPL", "GOOGL", "MSFT", "AMZN", "TSLA", "NVDA", "META", "JPM", "V", "NFLX"]


def seed_profile(conn: sqlite3.Connection) -> None:
    """Insert the default user profile if absent."""
    conn.execute(
        "INSERT OR IGNORE INTO users_profile (id, cash_balance, created_at) VALUES (?, ?, ?)",
        (DEFAULT_USER, STARTING_CASH, now_iso()),
    )


def seed_watchlist(conn: sqlite3.Connection) -> None:
    """Insert the default watchlist tickers, skipping any already present."""
    conn.executemany(
        "INSERT OR IGNORE INTO watchlist (id, user_id, ticker, added_at) VALUES (?, ?, ?, ?)",
        [(new_id(), DEFAULT_USER, t, now_iso()) for t in DEFAULT_TICKERS],
    )


def init_db() -> None:
    """Create the database file, tables and seed data. Safe to call repeatedly."""
    db_path().parent.mkdir(parents=True, exist_ok=True)
    with closing(connect()) as conn, conn:
        conn.executescript(SCHEMA_FILE.read_text())
        fresh = conn.execute("SELECT 1 FROM users_profile LIMIT 1").fetchone() is None
        if fresh:
            seed_profile(conn)
            seed_watchlist(conn)
