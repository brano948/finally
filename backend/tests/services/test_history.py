"""Portfolio history window and ordering (PORT-03, TEST-02)."""

from datetime import UTC, datetime, timedelta

from app.config import DEFAULT_USER
from app.db.database import new_id
from app.services.portfolio import get_history


def hours_ago(hours: int) -> str:
    return (datetime.now(UTC) - timedelta(hours=hours)).isoformat()


def test_history_empty_database(db):
    assert get_history(db) == []


async def test_history_24h_window_oldest_first(db):
    async with db.write() as conn:
        for total, age in ((222.0, 1), (333.0, 25), (111.0, 23)):
            conn.execute(
                "INSERT INTO portfolio_snapshots (id, user_id, total_value, recorded_at) "
                "VALUES (?, ?, ?, ?)",
                (new_id(), DEFAULT_USER, total, hours_ago(age)),
            )
    totals = [row["total_value"] for row in get_history(db)]
    assert totals == [111.0, 222.0]
