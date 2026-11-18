"""Database init, seeding and transactional writes."""

import pytest

from app.db import Database


@pytest.fixture
def db(tmp_path):
    database = Database(tmp_path / "t.db")
    database.init()
    yield database
    database.close()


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
