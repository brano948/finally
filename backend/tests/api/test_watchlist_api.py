"""HTTP contract of the watchlist routes."""


def test_post_adds_ticker_then_get_lists_it(frozen_client):
    response = frozen_client.post("/api/watchlist", json={"ticker": "PYPL"})
    assert response.status_code == 200
    assert response.json() == {"ticker": "PYPL"}
    entries = frozen_client.get("/api/watchlist").json()
    entry = next(e for e in entries if e["ticker"] == "PYPL")
    assert entry["price"] == 100.0
    assert "PYPL" in frozen_client.app.state.source.get_tickers()
