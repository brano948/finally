"""POST /api/portfolio/trade over HTTP."""

from app.routes import portfolio as portfolio_route
from app.services import portfolio as portfolio_service


def snapshot_count(client) -> int:
    return client.app.state.db.query_one("SELECT COUNT(*) FROM portfolio_snapshots")[0]


def cash(client) -> float:
    return client.app.state.db.query_one("SELECT cash_balance FROM users_profile")[0]


def test_buy_fills_at_cache_price_and_records_snapshot(frozen_client):
    before = snapshot_count(frozen_client)
    response = frozen_client.post(
        "/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 10, "side": "buy"}
    )
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"id", "ticker", "side", "quantity", "price", "executed_at"}
    assert body["price"] == 100.0
    assert body["quantity"] == 10.0
    assert cash(frozen_client) == 9000.0
    position = frozen_client.app.state.db.query_one(
        "SELECT quantity, avg_cost FROM positions WHERE ticker = 'AAPL'"
    )
    assert position["quantity"] == 10.0
    assert position["avg_cost"] == 100.0
    assert snapshot_count(frozen_client) - before == 1


def test_route_calls_shared_execute_trade():
    assert portfolio_route.execute_trade is portfolio_service.execute_trade
