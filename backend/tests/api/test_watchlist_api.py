"""API tests for watchlist, reset and chat routes."""

from tests.api.test_portfolio_api import set_price, trade


def tickers(client):
    return [w["ticker"] for w in client.get("/api/watchlist").json()]


def test_default_watchlist_has_prices(client):
    rows = client.get("/api/watchlist").json()
    assert len(rows) == 10
    assert all(r["price"] is not None for r in rows)


def test_add_and_remove(client):
    assert client.post("/api/watchlist", json={"ticker": " pypl "}).json() == {"ticker": "PYPL"}
    assert "PYPL" in tickers(client)
    assert client.delete("/api/watchlist/pypl").status_code == 200
    assert "PYPL" not in tickers(client)
    assert "PYPL" not in client.app.state.source.get_tickers()


def test_duplicate_and_missing(client):
    r = client.post("/api/watchlist", json={"ticker": "AAPL"})
    assert r.json()["error"] == "duplicate_watchlist"
    r = client.delete("/api/watchlist/ZZZ")
    assert r.json()["error"] == "not_in_watchlist"


def test_invalid_ticker(client):
    r = client.post("/api/watchlist", json={"ticker": "bad1"})
    assert r.status_code == 400 and r.json()["error"] == "invalid_ticker"


def test_remove_ticker_with_position_keeps_price(client):
    set_price(client, "AAPL", 100.0)
    trade(client, quantity=1)
    client.delete("/api/watchlist/AAPL")
    assert "AAPL" in client.app.state.source.get_tickers()
    assert client.app.state.cache.get_price("AAPL") is not None
    assert client.get("/api/portfolio").json()["positions"][0]["ticker"] == "AAPL"


def test_reset(client):
    set_price(client, "AAPL", 100.0)
    trade(client)
    client.delete("/api/watchlist/MSFT")
    assert client.post("/api/portfolio/reset").status_code == 200
    body = client.get("/api/portfolio").json()
    assert body["cash_balance"] == 10000.0 and body["positions"] == []
    assert len(tickers(client)) == 10
    assert client.get("/api/portfolio/history").json() == []


def test_chat_missing_token(client, monkeypatch, tmp_path):
    monkeypatch.setattr("app.llm.client.ENV_FILE", tmp_path / "missing.env")
    for name in ("LLM_MOCK", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL", "ANTHROPIC_MODEL"):
        monkeypatch.delenv(name, raising=False)
    r = client.post("/api/chat", json={"message": "hi"})
    assert r.status_code == 503 and r.json()["error"] == "llm_not_configured"


def test_chat_mock_buy_and_history(client, monkeypatch):
    monkeypatch.setenv("LLM_MOCK", "true")
    r = client.post("/api/chat", json={"message": "please buy"})
    assert r.json()["actions"]["trades"][0]["status"] == "executed"
    assert [m["role"] for m in client.get("/api/chat").json()] == ["user", "assistant"]
