"""GET /api/portfolio/history over HTTP."""

from datetime import UTC, datetime, timedelta

import pytest

from app.config import DEFAULT_USER
from app.db.database import new_id


def buy_aapl(client):
    response = client.post(
        "/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 10, "side": "buy"}
    )
    assert response.status_code == 200


async def insert_snapshot(db, total_value: float, recorded_at: str) -> None:
    async with db.write() as conn:
        conn.execute(
            "INSERT INTO portfolio_snapshots (id, user_id, total_value, recorded_at) "
            "VALUES (?, ?, ?, ?)",
            (new_id(), DEFAULT_USER, total_value, recorded_at),
        )


def test_history_route_returns_bare_list_with_two_keys(frozen_client):
    buy_aapl(frozen_client)
    body = frozen_client.get("/api/portfolio/history").json()
    assert isinstance(body, list)
    assert body
    assert all(set(item) == {"total_value", "recorded_at"} for item in body)


def test_history_grows_by_one_after_trade(frozen_client):
    before = len(frozen_client.get("/api/portfolio/history").json())
    buy_aapl(frozen_client)
    after = frozen_client.get("/api/portfolio/history").json()
    assert len(after) == before + 1
    assert after[-1]["total_value"] == pytest.approx(10000.0, abs=0.01)


def test_history_window_excludes_25h_and_includes_23h(frozen_client):
    db = frozen_client.app.state.db
    now = datetime.now(UTC)
    for total, age in ((333.0, 25), (111.0, 23)):
        stamp = (now - timedelta(hours=age)).isoformat()
        frozen_client.portal.call(insert_snapshot, db, total, stamp)
    body = frozen_client.get("/api/portfolio/history").json()
    totals = [item["total_value"] for item in body]
    assert 111.0 in totals
    assert 333.0 not in totals
    stamps = [item["recorded_at"] for item in body]
    assert stamps == sorted(stamps)
