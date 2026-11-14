"""Data-access functions. Reads are plain functions; writes take a connection (see write_tx)."""

import json
import sqlite3
from typing import Any

from db.connection import DEFAULT_USER, fetch_all, fetch_one, new_id, now_iso
from db.init import STARTING_CASH, seed_watchlist

U = DEFAULT_USER


# ---- reads ----


def get_cash() -> float:
    """Return the user's cash balance."""
    return fetch_one("SELECT cash_balance FROM users_profile WHERE id=?", (U,))["cash_balance"]


def list_positions() -> list[dict[str, Any]]:
    """Return all open positions ordered by ticker."""
    return fetch_all(
        "SELECT ticker, quantity, avg_cost, updated_at FROM positions "
        "WHERE user_id=? ORDER BY ticker",
        (U,),
    )


def get_position(ticker: str) -> dict[str, Any] | None:
    """Return one position or None."""
    return fetch_one(
        "SELECT ticker, quantity, avg_cost, updated_at FROM positions WHERE user_id=? AND ticker=?",
        (U, ticker),
    )


def list_watchlist() -> list[str]:
    """Return watchlist tickers in the order they were added."""
    rows = fetch_all("SELECT ticker FROM watchlist WHERE user_id=? ORDER BY added_at, rowid", (U,))
    return [r["ticker"] for r in rows]


def list_snapshots(since_iso: str) -> list[dict[str, Any]]:
    """Return snapshots recorded at or after since_iso, oldest first."""
    return fetch_all(
        "SELECT total_value, recorded_at FROM portfolio_snapshots "
        "WHERE user_id=? AND recorded_at>=? ORDER BY recorded_at, rowid",
        (U, since_iso),
    )


def list_chat(limit: int = 20) -> list[dict[str, Any]]:
    """Return the last `limit` chat messages, oldest first, with actions decoded."""
    rows = fetch_all(
        "SELECT id, role, content, actions, created_at FROM chat_messages "
        "WHERE user_id=? ORDER BY created_at DESC, rowid DESC LIMIT ?",
        (U, limit),
    )
    for r in rows:
        r["actions"] = json.loads(r["actions"]) if r["actions"] else None
    return rows[::-1]


# ---- writes: call through write_tx(fn, *args) ----


def set_cash(conn: sqlite3.Connection, cash: float) -> None:
    """Set the cash balance."""
    conn.execute("UPDATE users_profile SET cash_balance=? WHERE id=?", (cash, U))


def upsert_position(
    conn: sqlite3.Connection, ticker: str, quantity: float, avg_cost: float
) -> None:
    """Insert or replace the position for a ticker."""
    conn.execute(
        "INSERT INTO positions (id, user_id, ticker, quantity, avg_cost, updated_at) "
        "VALUES (?, ?, ?, ?, ?, ?) "
        "ON CONFLICT (user_id, ticker) DO UPDATE SET "
        "quantity=excluded.quantity, avg_cost=excluded.avg_cost, updated_at=excluded.updated_at",
        (new_id(), U, ticker, quantity, avg_cost, now_iso()),
    )


def delete_position(conn: sqlite3.Connection, ticker: str) -> None:
    """Delete the position row for a ticker."""
    conn.execute("DELETE FROM positions WHERE user_id=? AND ticker=?", (U, ticker))


def insert_trade(
    conn: sqlite3.Connection, ticker: str, side: str, quantity: float, price: float
) -> None:
    """Append a row to the trade log."""
    conn.execute(
        "INSERT INTO trades (id, user_id, ticker, side, quantity, price, executed_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (new_id(), U, ticker, side, quantity, price, now_iso()),
    )


def insert_snapshot(conn: sqlite3.Connection, total_value: float) -> None:
    """Record a portfolio value snapshot."""
    conn.execute(
        "INSERT INTO portfolio_snapshots (id, user_id, total_value, recorded_at) "
        "VALUES (?, ?, ?, ?)",
        (new_id(), U, total_value, now_iso()),
    )


def apply_trade(
    conn: sqlite3.Connection,
    ticker: str,
    side: str,
    quantity: float,
    price: float,
    new_cash: float,
    new_position: tuple[float, float] | None,
) -> None:
    """Apply a trade as one unit: cash update, position upsert or delete, trade insert.

    new_position is (quantity, avg_cost) after the trade, or None to delete the position.
    Run through write_tx so all statements share one transaction.
    """
    set_cash(conn, new_cash)
    if new_position is None:
        delete_position(conn, ticker)
    else:
        upsert_position(conn, ticker, *new_position)
    insert_trade(conn, ticker, side, quantity, price)


def add_watchlist(conn: sqlite3.Connection, ticker: str) -> bool:
    """Add a ticker. Return False if it was already on the watchlist."""
    cur = conn.execute(
        "INSERT OR IGNORE INTO watchlist (id, user_id, ticker, added_at) VALUES (?, ?, ?, ?)",
        (new_id(), U, ticker, now_iso()),
    )
    return cur.rowcount == 1


def remove_watchlist(conn: sqlite3.Connection, ticker: str) -> bool:
    """Remove a ticker. Return False if it was not on the watchlist."""
    cur = conn.execute("DELETE FROM watchlist WHERE user_id=? AND ticker=?", (U, ticker))
    return cur.rowcount == 1


def insert_chat(
    conn: sqlite3.Connection, role: str, content: str, actions: dict | None = None
) -> str:
    """Store a chat message and return its id."""
    msg_id = new_id()
    conn.execute(
        "INSERT INTO chat_messages (id, user_id, role, content, actions, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (msg_id, U, role, content, json.dumps(actions) if actions is not None else None, now_iso()),
    )
    return msg_id


def reset_all(conn: sqlite3.Connection) -> None:
    """Reset to $10,000, clear positions, trades, snapshots and chat, restore default watchlist."""
    for table in ("positions", "trades", "portfolio_snapshots", "chat_messages", "watchlist"):
        conn.execute(f"DELETE FROM {table} WHERE user_id=?", (U,))
    set_cash(conn, STARTING_CASH)
    seed_watchlist(conn)
