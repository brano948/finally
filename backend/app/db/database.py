"""SQLite connection with one write lock and startup initialisation."""

import asyncio
import sqlite3
import uuid
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path

from app.config import DEFAULT_TICKERS, DEFAULT_USER, STARTING_CASH

SCHEMA = (Path(__file__).parent / "schema.sql").read_text()


def now() -> str:
    """Current UTC time as an ISO timestamp."""
    return datetime.now(UTC).isoformat()


def new_id() -> str:
    """New UUID string for a primary key."""
    return str(uuid.uuid4())


class Database:
    """A write connection and a separate read connection on one WAL file.

    Every write goes through `write()`, which holds the lock and wraps the
    block in a single transaction, so a trade (cash update, position upsert,
    trade insert) is atomic. Reads use their own connection and see only
    committed data, even while a `write()` block is suspended at an await.
    """

    def __init__(self, path: Path | str):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = self.connect(path)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.reader = self.connect(path)
        self._lock = asyncio.Lock()

    @staticmethod
    def connect(path: Path | str) -> sqlite3.Connection:
        """Open an autocommit connection returning Row objects."""
        conn = sqlite3.connect(path, check_same_thread=False, autocommit=True)
        conn.row_factory = sqlite3.Row
        return conn

    def init(self) -> None:
        """Create tables and seed default data when the profile is missing."""
        self.conn.executescript(SCHEMA)
        if not self.query_one("SELECT 1 FROM users_profile WHERE id = ?", (DEFAULT_USER,)):
            self.seed()

    def seed(self) -> None:
        """Insert the default profile and the ten default watchlist tickers."""
        self.conn.execute("BEGIN")
        try:
            self.conn.execute(
                "INSERT INTO users_profile (id, cash_balance, created_at) VALUES (?, ?, ?)",
                (DEFAULT_USER, STARTING_CASH, now()),
            )
            self.seed_watchlist()
            self.conn.execute("COMMIT")
        except BaseException:
            self.rollback()
            raise

    def rollback(self) -> None:
        """Roll back the open transaction, if SQLite has not already done so."""
        if self.conn.in_transaction:
            self.conn.execute("ROLLBACK")

    def seed_watchlist(self) -> None:
        """Insert the default tickers (caller owns the transaction)."""
        self.conn.executemany(
            "INSERT INTO watchlist (id, user_id, ticker, added_at) VALUES (?, ?, ?, ?)",
            [(new_id(), DEFAULT_USER, t, now()) for t in DEFAULT_TICKERS],
        )

    def query(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        """Run a read query."""
        return self.reader.execute(sql, params).fetchall()

    def query_one(self, sql: str, params: tuple = ()) -> sqlite3.Row | None:
        """Run a read query returning at most one row."""
        return self.reader.execute(sql, params).fetchone()

    @asynccontextmanager
    async def write(self):
        """Serialise writers and run the block in one transaction."""
        async with self._lock:
            self.conn.execute("BEGIN")
            try:
                yield self.conn
                self.conn.execute("COMMIT")
            except BaseException:
                self.rollback()
                raise

    def close(self) -> None:
        """Close both connections."""
        self.reader.close()
        self.conn.close()
