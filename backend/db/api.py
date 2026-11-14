"""Convenience API over queries: reads, and async writes under the write lock."""

import sqlite3
from typing import Any

from db import queries as q
from db.connection import DEFAULT_USER, write_tx

get_cash = q.get_cash
get_position = q.get_position
get_watchlist = q.list_watchlist
get_snapshots = q.list_snapshots


def get_positions() -> list[dict[str, Any]]:
    """Return all open positions as dicts with ticker, quantity, avg_cost."""
    return q.list_positions()


def get_chat_history(limit: int = 20) -> list[dict[str, Any]]:
    """Return the last `limit` chat messages, oldest first, actions parsed."""
    return q.list_chat(limit)


def tracked_tickers() -> list[str]:
    """Return the union of watchlist and open-position tickers."""
    tickers = q.list_watchlist()
    tickers += [p["ticker"] for p in q.list_positions() if p["ticker"] not in tickers]
    return tickers


def _trade(conn: sqlite3.Connection, ticker: str, side: str, qty: float, price: float) -> None:
    cash = conn.execute(
        "SELECT cash_balance FROM users_profile WHERE id=?", (DEFAULT_USER,)
    ).fetchone()[0]
    row = conn.execute(
        "SELECT quantity, avg_cost FROM positions WHERE user_id=? AND ticker=?",
        (DEFAULT_USER, ticker),
    ).fetchone()
    held, avg = (row[0], row[1]) if row else (0.0, 0.0)
    if side == "buy":
        cost = qty * price
        if cost > cash + 1e-9:
            raise ValueError("insufficient_cash")
        new_qty = held + qty
        new_pos = (new_qty, (held * avg + cost) / new_qty)
        new_cash = cash - cost
    else:
        if qty > held + 1e-9:
            raise ValueError("insufficient_shares")
        new_qty = round(held - qty, 4)
        new_pos = (new_qty, avg) if new_qty > 0 else None
        new_cash = cash + qty * price
    q.apply_trade(conn, ticker, side, qty, price, new_cash, new_pos)


async def apply_trade(ticker: str, side: str, quantity: float, price: float) -> None:
    """Atomically check and apply a trade; raises ValueError insufficient_cash/insufficient_shares."""
    await write_tx(_trade, ticker, side, quantity, price)


async def add_watchlist(ticker: str) -> bool:
    """Add a ticker; False if already present."""
    return await write_tx(q.add_watchlist, ticker)


async def remove_watchlist(ticker: str) -> bool:
    """Remove a ticker; False if absent."""
    return await write_tx(q.remove_watchlist, ticker)


async def record_snapshot(total_value: float) -> None:
    """Store a portfolio value snapshot."""
    await write_tx(q.insert_snapshot, total_value)


async def add_chat_message(role: str, content: str, actions: dict | None = None) -> str:
    """Store a chat message and return its id."""
    return await write_tx(q.insert_chat, role, content, actions)


async def reset_all() -> None:
    """Reset cash, positions, trades, snapshots, chat and default watchlist."""
    await write_tx(q.reset_all)
