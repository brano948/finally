"""Database init, seeding and transactional writes."""

import asyncio
import sqlite3

import pytest

from app.db import Database
from app.db.database import new_id, now

TABLES = [
    "users_profile",
    "watchlist",
    "positions",
    "trades",
    "portfolio_snapshots",
    "chat_messages",
]


@pytest.fixture
def db(tmp_path):
    database = Database(tmp_path / "t.db")
    database.init()
    yield database
    database.close()


@pytest.fixture
def fresh_db(tmp_path):
    """A Database on a new file, without init."""
    database = Database(tmp_path / "fresh.db")
    yield database
    database.close()


def counts(database) -> dict[str, int]:
    """Row count of each of the six tables."""
    return {t: len(database.query(f"SELECT * FROM {t}")) for t in TABLES}


def add_sample_rows(database) -> None:
    """Put one row into positions, trades, portfolio_snapshots and chat_messages."""
    c = database.conn
    c.execute(
        "INSERT INTO positions (id, user_id, ticker, quantity, avg_cost, updated_at)"
        " VALUES (?, 'default', 'AAPL', 2.0, 190.0, ?)",
        (new_id(), now()),
    )
    c.execute(
        "INSERT INTO trades (id, user_id, ticker, side, quantity, price, executed_at)"
        " VALUES (?, 'default', 'AAPL', 'buy', 2.0, 190.0, ?)",
        (new_id(), now()),
    )
    c.execute(
        "INSERT INTO portfolio_snapshots (id, user_id, total_value, recorded_at)"
        " VALUES (?, 'default', 10000.0, ?)",
        (new_id(), now()),
    )
    c.execute(
        "INSERT INTO chat_messages (id, user_id, role, content, actions, created_at)"
        " VALUES (?, 'default', 'user', 'hello', NULL, ?)",
        (new_id(), now()),
    )


def test_seeds_profile_and_watchlist(db):
    assert db.query_one("SELECT cash_balance FROM users_profile")["cash_balance"] == 10000.0
    tickers = [r["ticker"] for r in db.query("SELECT ticker FROM watchlist")]
    assert sorted(tickers) == sorted(
        ["AAPL", "GOOGL", "MSFT", "AMZN", "TSLA", "NVDA", "META", "JPM", "V", "NFLX"]
    )


def test_init_is_idempotent(db):
    db.init()
    assert len(db.query("SELECT * FROM watchlist")) == 10


async def test_write_rolls_back_on_error(db):
    with pytest.raises(RuntimeError):
        async with db.write() as conn:
            conn.execute("UPDATE users_profile SET cash_balance = 1")
            raise RuntimeError("boom")
    assert db.query_one("SELECT cash_balance FROM users_profile")["cash_balance"] == 10000.0


def test_creates_all_tables(db):
    """A fresh database file holds all six tables."""
    rows = db.query("SELECT name FROM sqlite_master WHERE type = 'table'")
    names = {r["name"] for r in rows}
    assert set(TABLES) <= names


def test_restart_keeps_every_row_count(db, tmp_path):
    """Closing and reopening the same file, then init, adds no rows."""
    add_sample_rows(db)
    before = counts(db)
    db.close()

    reopened = Database(tmp_path / "t.db")
    reopened.init()
    after = counts(reopened)
    reopened.close()

    assert before == after
    assert after == {
        "users_profile": 1,
        "watchlist": 10,
        "positions": 1,
        "trades": 1,
        "portfolio_snapshots": 1,
        "chat_messages": 1,
    }


def test_database_rejects_duplicate_watchlist_ticker(db):
    """UNIQUE (user_id, ticker) is enforced by the database, per user."""
    sql = "INSERT INTO watchlist (id, user_id, ticker, added_at) VALUES (?, ?, 'AAPL', ?)"
    with pytest.raises(sqlite3.IntegrityError):
        db.conn.execute(sql, (new_id(), "default", now()))
    assert len(db.query("SELECT * FROM watchlist")) == 10

    db.conn.execute(sql, (new_id(), "other", now()))
    assert len(db.query("SELECT * FROM watchlist")) == 11


def test_database_rejects_duplicate_positions_ticker(db):
    """UNIQUE (user_id, ticker) on positions is enforced per user."""
    sql = (
        "INSERT INTO positions (id, user_id, ticker, quantity, avg_cost, updated_at)"
        " VALUES (?, ?, 'AAPL', 1.0, 100.0, ?)"
    )
    db.conn.execute(sql, (new_id(), "default", now()))
    with pytest.raises(sqlite3.IntegrityError):
        db.conn.execute(sql, (new_id(), "default", now()))

    db.conn.execute(sql, (new_id(), "other", now()))
    assert len(db.query("SELECT * FROM positions")) == 2


async def test_concurrent_writers_serialise(db):
    """Twenty interleaved read-modify-write blocks all land through the write lock."""

    async def bump():
        async with db.write() as conn:
            cash = conn.execute("SELECT cash_balance FROM users_profile").fetchone()[0]
            await asyncio.sleep(0)
            conn.execute("UPDATE users_profile SET cash_balance = ?", (cash + 1,))

    await asyncio.gather(*(bump() for _ in range(20)))
    assert db.query_one("SELECT cash_balance FROM users_profile")["cash_balance"] == 10020.0


def test_user_id_defaults_on_all_six_tables(db):
    """Every table has a user_id column that is NOT NULL with default 'default'."""
    for table in TABLES:
        columns = {r["name"]: r for r in db.query(f"PRAGMA table_info({table})")}
        assert "user_id" in columns, table
        assert columns["user_id"]["notnull"] == 1, table
        assert columns["user_id"]["dflt_value"] == "'default'", table


def test_failed_seed_rolls_back_and_next_init_recovers(fresh_db, monkeypatch):
    """A seed that fails part-way leaves no open transaction and no rows."""

    def boom():
        raise RuntimeError("seed failed")

    with monkeypatch.context() as m:
        m.setattr(fresh_db, "seed_watchlist", boom)
        with pytest.raises(RuntimeError):
            fresh_db.init()
        assert not fresh_db.conn.in_transaction
        assert len(fresh_db.query("SELECT * FROM users_profile")) == 0

    fresh_db.init()
    assert len(fresh_db.query("SELECT * FROM users_profile")) == 1
    assert len(fresh_db.query("SELECT * FROM watchlist")) == 10


def test_init_seeds_empty_tables(db):
    """Init reseeds the profile and watchlist when both tables are empty."""
    db.conn.execute("DELETE FROM watchlist")
    db.conn.execute("DELETE FROM users_profile")
    db.init()
    assert db.query_one("SELECT cash_balance FROM users_profile")["cash_balance"] == 10000.0
    assert len(db.query("SELECT * FROM users_profile")) == 1
    assert len(db.query("SELECT * FROM watchlist")) == 10


class FailingCommit:
    """Connection wrapper whose first COMMIT raises."""

    def __init__(self, conn):
        self._conn = conn
        self.fail = True

    def execute(self, sql, *args):
        if sql == "COMMIT" and self.fail:
            self.fail = False
            raise sqlite3.OperationalError("simulated COMMIT failure")
        return self._conn.execute(sql, *args)

    def __getattr__(self, name):
        return getattr(self._conn, name)


async def test_write_recovers_after_commit_failure(db):
    db.conn = FailingCommit(db.conn)
    with pytest.raises(sqlite3.OperationalError, match="simulated COMMIT"):
        async with db.write() as conn:
            conn.execute("UPDATE users_profile SET cash_balance = 1")
    assert not db.conn.in_transaction
    async with db.write() as conn:
        conn.execute("UPDATE users_profile SET cash_balance = 2")
    assert db.query_one("SELECT cash_balance FROM users_profile")[0] == 2


async def test_write_keeps_original_error_when_sqlite_already_rolled_back(db):
    with pytest.raises(ValueError, match="original"):
        async with db.write() as conn:
            conn.execute("ROLLBACK")
            raise ValueError("original")


async def test_reads_ignore_uncommitted_write_in_flight(db):
    with pytest.raises(RuntimeError):
        async with db.write() as conn:
            conn.execute("UPDATE users_profile SET cash_balance = 1")
            await asyncio.sleep(0)
            cash = db.query_one("SELECT cash_balance FROM users_profile")[0]
            assert cash == 10000.0
            raise RuntimeError("rollback")
