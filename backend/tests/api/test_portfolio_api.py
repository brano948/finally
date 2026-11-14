"""API tests for health, portfolio and trade routes."""


def set_price(client, ticker, price):
    client.app.state.cache.update(ticker, price)


def trade(client, ticker="AAPL", quantity=10, side="buy"):
    return client.post("/api/portfolio/trade", json={"ticker": ticker, "quantity": quantity, "side": side})


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_fresh_portfolio(client):
    body = client.get("/api/portfolio").json()
    assert body["cash_balance"] == 10000.0
    assert body["total_value"] == 10000.0
    assert body["positions"] == []


def test_buy_then_portfolio(client):
    set_price(client, "AAPL", 100.0)
    r = trade(client)
    assert r.status_code == 200 and r.json()["price"] == 100.0
    body = client.get("/api/portfolio").json()
    assert body["cash_balance"] == 9000.0
    assert body["positions"][0]["ticker"] == "AAPL"
    set_price(client, "AAPL", 110.0)
    body = client.get("/api/portfolio").json()
    assert body["unrealized_pnl"] == 100.0
    assert body["total_value"] == 10100.0
    assert round(body["positions"][0]["pnl_percent"], 6) == 10.0


def test_full_sell_removes_position(client):
    set_price(client, "AAPL", 100.0)
    trade(client)
    assert trade(client, side="sell").status_code == 200
    assert client.get("/api/portfolio").json()["positions"] == []


def test_insufficient_cash(client):
    set_price(client, "AAPL", 100.0)
    r = trade(client, quantity=1000)
    assert r.status_code == 400
    assert r.json()["error"] == "insufficient_cash"


def test_insufficient_shares(client):
    r = trade(client, side="sell")
    assert r.status_code == 400
    assert r.json()["error"] == "insufficient_shares"


def test_invalid_inputs(client):
    assert trade(client, ticker="TOOLONG").json()["error"] == "invalid_ticker"
    assert trade(client, quantity=0).json()["error"] == "invalid_quantity"
    assert trade(client, quantity=-1).status_code == 400


def test_trade_records_snapshot(client):
    set_price(client, "AAPL", 100.0)
    trade(client)
    history = client.get("/api/portfolio/history").json()
    assert len(history) == 1
    assert history[0]["total_value"] == 10000.0


def test_trade_non_watchlist_ticker_is_tracked(client):
    r = trade(client, ticker="pypl", quantity=1)
    assert r.status_code == 200
    assert "PYPL" in client.app.state.source.get_tickers()
