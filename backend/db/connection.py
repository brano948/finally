"""SQLite connection helpers, database path and the shared write lock."""

import asyncio
import os
import sqlite3
import uuid
from collections.abc import Callable
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

DEFAULT_USER = "default"
DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "db" / "finally.db"
WRITE_LOCK = asyncio.Lock()


def db_path() -> Path:
    """Return the SQLite file path: env DB_PATH if set, else db/finally.db at the project root."""
    return Path(os.environ.get("DB_PATH") or DEFAULT_DB_PATH)


def connect() -> sqlite3.Connection:
    """Open a connection whose rows behave like mappings."""
    conn = sqlite3.connect(db_path())
    conn.row_factory = sqlite3.Row
    return conn


def fetch_all(sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    """Run a read query and return its rows as dicts."""
    with closing(connect()) as conn:
        return [dict(row) for row in conn.execute(sql, params).fetchall()]


def fetch_one(sql: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
    """Run a read query and return its first row as a dict, or None."""
    with closing(connect()) as conn:
        row = conn.execute(sql, params).fetchone()
    return dict(row) if row else None


async def write_tx[T](fn: Callable[..., T], *args: Any) -> T:
    """Run fn(conn, *args) in one transaction while holding the write lock."""
    async with WRITE_LOCK:
        with closing(connect()) as conn, conn:
            return fn(conn, *args)


def new_id() -> str:
    """Return a new UUID string for a primary key."""
    return str(uuid.uuid4())


def now_iso() -> str:
    """Return the current UTC time as an ISO 8601 string."""
    return datetime.now(UTC).isoformat()
