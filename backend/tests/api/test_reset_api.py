"""HTTP contract of POST /api/portfolio/reset."""

from app.config import DEFAULT_TICKERS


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
