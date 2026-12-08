"""POST /api/portfolio/trade over HTTP."""

from unittest.mock import AsyncMock

from massive.exceptions import BadResponse
from urllib3.exceptions import MaxRetryError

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


def post_trade(client, ticker="AAPL", quantity=1, side="buy"):
    return client.post(
        "/api/portfolio/trade", json={"ticker": ticker, "quantity": quantity, "side": side}
    )


def test_padded_lowercase_ticker_accepted(frozen_client):
    response = post_trade(frozen_client, ticker=" aapl ")
    assert response.status_code == 200
    assert response.json()["ticker"] == "AAPL"


def test_quantity_rounded_to_4dp_over_http(frozen_client):
    response = post_trade(frozen_client, quantity=1.23456)
    assert response.json()["quantity"] == 1.2346


def test_malformed_ticker_400(frozen_client):
    response = post_trade(frozen_client, ticker="AB1")
    assert response.status_code == 400
    body = response.json()
    assert body["error"] == "invalid_ticker"
    assert body["detail"]


def test_nan_and_infinite_quantity_400(frozen_client):
    for literal in ("NaN", "Infinity"):
        response = frozen_client.post(
            "/api/portfolio/trade",
            content='{"ticker": "AAPL", "quantity": %s, "side": "buy"}' % literal,
            headers={"Content-Type": "application/json"},
        )
        assert response.status_code == 400
        assert response.json()["error"] == "invalid_quantity"


def test_zero_quantity_400(frozen_client):
    response = post_trade(frozen_client, quantity=0)
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_quantity"


def test_insufficient_cash_400_and_state_unchanged(frozen_client):
    response = post_trade(frozen_client, quantity=101)
    assert response.status_code == 400
    assert response.json()["error"] == "insufficient_cash"
    assert cash(frozen_client) == 10000.0


def test_oversell_400_and_state_unchanged(frozen_client):
    post_trade(frozen_client, quantity=10)
    response = post_trade(frozen_client, quantity=11, side="sell")
    assert response.status_code == 400
    assert response.json()["error"] == "insufficient_shares"
    position = frozen_client.app.state.db.query_one(
        "SELECT quantity FROM positions WHERE ticker = 'AAPL'"
    )
    assert position["quantity"] == 10.0


def test_sell_without_position_400(frozen_client):
    response = post_trade(frozen_client, side="sell")
    assert response.status_code == 400
    assert response.json()["error"] == "insufficient_shares"


def test_off_watchlist_ticker_trades(frozen_client):
    response = post_trade(frozen_client, ticker="PYPL")
    assert response.status_code == 200
    assert response.json()["price"] == 100.0


def test_unknown_ticker_404(frozen_client, monkeypatch):
    source = frozen_client.app.state.source
    monkeypatch.setattr(source, "validate_ticker", AsyncMock(return_value=False))
    response = post_trade(frozen_client, ticker="NOPE")
    assert response.status_code == 404
    body = response.json()
    assert body["error"] == "unknown_ticker"
    assert body["detail"]


def test_massive_bad_response_502_generic(frozen_client, monkeypatch):
    source = frozen_client.app.state.source
    monkeypatch.setattr(
        source, "validate_ticker", AsyncMock(side_effect=BadResponse("secret upstream body"))
    )
    response = post_trade(frozen_client, ticker="NOPE")
    assert response.status_code == 502
    assert response.json()["error"] == "market_unavailable"
    assert "secret upstream body" not in response.text


def test_massive_http_error_502_generic(frozen_client, monkeypatch):
    source = frozen_client.app.state.source
    monkeypatch.setattr(
        source,
        "validate_ticker",
        AsyncMock(side_effect=MaxRetryError(None, "/v2/snapshot")),
    )
    response = post_trade(frozen_client, ticker="NOPE")
    assert response.status_code == 502
    assert response.json()["error"] == "market_unavailable"
    assert "/v2/snapshot" not in response.text


def test_rejected_new_ticker_untracked_over_http(frozen_client):
    response = post_trade(frozen_client, ticker="PYPL", quantity=1000000)
    assert response.status_code == 400
    assert response.json()["error"] == "insufficient_cash"
    assert "PYPL" not in frozen_client.app.state.source.get_tickers()


def test_zero_cached_price_buy_502(frozen_client):
    frozen_client.app.state.cache.update("AAPL", 0.0)
    response = post_trade(frozen_client)
    assert response.status_code == 502
    assert response.json()["error"] == "market_unavailable"
