"""Tests for schema creation and seeding."""

from contextlib import closing

from db.connection import connect, fetch_all, fetch_one
from db.init import DEFAULT_TICKERS, init_db

TABLES = {
    "users_profile",
    "watchlist",
    "positions",
    "trades",
    "portfolio_snapshots",
    "chat_messages",
}


def test_creates_all_tables(db_file):
    rows = fetch_all("SELECT name FROM sqlite_master WHERE type='table'")
    assert TABLES <= {r["name"] for r in rows}


def test_seeds_profile_and_watchlist(db_file):
    assert fetch_one("SELECT cash_balance FROM users_profile WHERE id='default'") == {
        "cash_balance": 10000.0
    }
    tickers = [r["ticker"] for r in fetch_all("SELECT ticker FROM watchlist")]
    assert sorted(tickers) == sorted(DEFAULT_TICKERS)


def test_init_is_idempotent(db_file):
    init_db()
    assert len(fetch_all("SELECT 1 FROM users_profile")) == 1
    assert len(fetch_all("SELECT 1 FROM watchlist")) == 10


def test_init_does_not_reseed_emptied_watchlist(db_file):
    with closing(connect()) as conn, conn:
        conn.execute("DELETE FROM watchlist")
    init_db()
    assert fetch_all("SELECT 1 FROM watchlist") == []
