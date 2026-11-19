"""GET /api/portfolio over HTTP."""

import pytest


def post_trade(client, side, quantity, ticker="AAPL"):
    response = client.post(
        "/api/portfolio/trade", json={"ticker": ticker, "quantity": quantity, "side": side}
    )
    assert response.status_code == 200


def test_get_portfolio_after_buy_tracer(frozen_client):
    post_trade(frozen_client, "buy", 10)
    response = frozen_client.get("/api/portfolio")
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"cash_balance", "total_value", "unrealized_pnl", "positions"}
    assert body["cash_balance"] == pytest.approx(9000.0)
    assert body["total_value"] == pytest.approx(10000.0)
    assert body["unrealized_pnl"] == pytest.approx(0.0)
    assert len(body["positions"]) == 1
    pos = body["positions"][0]
    assert pos["ticker"] == "AAPL"
    assert pos["quantity"] == pytest.approx(10.0)
    assert pos["avg_cost"] == pytest.approx(100.0)
    assert pos["current_price"] == pytest.approx(100.0)
    assert pos["market_value"] == pytest.approx(1000.0)
    assert pos["unrealized_pnl"] == pytest.approx(0.0)
    assert pos["pct_change"] == pytest.approx(0.0)


def test_get_portfolio_hand_loss_over_http(frozen_client):
    cache = frozen_client.app.state.cache
    post_trade(frozen_client, "buy", 10)
    cache.update("AAPL", 120.0)
    post_trade(frozen_client, "buy", 10)
    cache.update("AAPL", 90.0)
    post_trade(frozen_client, "sell", 5)

    body = frozen_client.get("/api/portfolio").json()
    assert body["cash_balance"] == pytest.approx(8250.0)
    assert body["total_value"] == pytest.approx(9600.0)
    assert body["unrealized_pnl"] == pytest.approx(-300.0)
    (pos,) = body["positions"]
    assert pos["ticker"] == "AAPL"
    assert pos["quantity"] == pytest.approx(15.0)
    assert pos["avg_cost"] == pytest.approx(110.0)
    assert pos["current_price"] == pytest.approx(90.0)
    assert pos["pct_change"] == pytest.approx(-0.181818, abs=1e-6)


def test_get_portfolio_unpriced_held_ticker_502(frozen_client):
    post_trade(frozen_client, "buy", 1)
    frozen_client.app.state.cache.remove("AAPL")

    response = frozen_client.get("/api/portfolio")
    assert response.status_code == 502
    assert response.json()["error"] == "market_unavailable"
