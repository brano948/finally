"""HTTP contract of POST /api/portfolio/reset."""

import app.routes.portfolio as routes
import app.services.reset as service
from app.config import DEFAULT_TICKERS, DEFAULT_USER
from app.db.database import new_id, now


def test_reset_end_to_end_over_http(frozen_client):
    assert frozen_client.post("/api/watchlist", json={"ticker": "PYPL"}).status_code == 200
    trade = {"ticker": "AAPL", "quantity": 1, "side": "buy"}
    assert frozen_client.post("/api/portfolio/trade", json=trade).status_code == 200

    response = frozen_client.post("/api/portfolio/reset")
    assert response.status_code == 200
    assert response.json() == {"cash_balance": 10000.0}

    body = frozen_client.get("/api/portfolio").json()
    assert body["cash_balance"] == 10000.0
    assert body["positions"] == []
    entries = frozen_client.get("/api/watchlist").json()
    assert [e["ticker"] for e in entries] == DEFAULT_TICKERS
    assert "PYPL" not in frozen_client.app.state.source.get_tickers()


def reset(client):
    return client.post("/api/portfolio/reset")


def count(client, table: str) -> int:
    row = client.app.state.db.query_one(f"SELECT COUNT(*) AS n FROM {table}")
    return row["n"]


def test_reset_returns_cash_balance_body(frozen_client):
    response = reset(frozen_client)
    assert response.status_code == 200
    assert response.json() == {"cash_balance": 10000.0}


def test_reset_clears_state_over_http(frozen_client):
    trade = {"ticker": "AAPL", "quantity": 1, "side": "buy"}
    assert frozen_client.post("/api/portfolio/trade", json=trade).status_code == 200
    assert frozen_client.post("/api/watchlist", json={"ticker": "PYPL"}).status_code == 200
    frozen_client.app.state.db.conn.execute(
        "INSERT INTO chat_messages (id, user_id, role, content, actions, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (new_id(), DEFAULT_USER, "user", "hi", None, now()),
    )
    assert count(frozen_client, "portfolio_snapshots") >= 1

    assert reset(frozen_client).status_code == 200

    for table in ("positions", "trades", "portfolio_snapshots", "chat_messages"):
        assert count(frozen_client, table) == 0
    body = frozen_client.get("/api/portfolio").json()
    assert body["cash_balance"] == 10000.0
    assert body["positions"] == []


def test_reset_restores_watchlist_and_tracking_over_http(frozen_client):
    assert frozen_client.post("/api/watchlist", json={"ticker": "PYPL"}).status_code == 200
    assert frozen_client.delete("/api/watchlist/GOOGL").status_code == 200

    assert reset(frozen_client).status_code == 200

    entries = frozen_client.get("/api/watchlist").json()
    assert [e["ticker"] for e in entries] == DEFAULT_TICKERS
    assert all(e["price"] == 100.0 for e in entries)
    assert set(frozen_client.app.state.source.get_tickers()) == set(DEFAULT_TICKERS)


def test_reset_history_is_empty_after_reset(frozen_client):
    assert reset(frozen_client).status_code == 200
    assert frozen_client.get("/api/portfolio/history").json() == []


def test_second_reset_is_idempotent(frozen_client):
    for _ in range(2):
        response = reset(frozen_client)
        assert response.status_code == 200
        assert response.json() == {"cash_balance": 10000.0}
    entries = frozen_client.get("/api/watchlist").json()
    assert [e["ticker"] for e in entries] == DEFAULT_TICKERS


def test_reset_route_is_post_only_with_error_envelope(frozen_client):
    pairs = {
        (route.path, method)
        for route in frozen_client.app.routes
        if hasattr(route, "methods")
        for method in route.methods
    }
    assert ("/api/portfolio/reset", "POST") in pairs
    response = frozen_client.get("/api/portfolio/reset")
    assert response.status_code == 405
    assert response.json()["error"] == "method_not_allowed"
    assert response.json()["detail"]


def test_reset_route_calls_shared_service():
    assert routes.reset_portfolio is service.reset_portfolio
