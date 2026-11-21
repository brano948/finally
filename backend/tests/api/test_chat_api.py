"""HTTP contract tests for /api/chat."""


def test_post_mock_buy_executes_and_returns_actions(frozen_client, monkeypatch):
    monkeypatch.setenv("LLM_MOCK", "true")
    resp = frozen_client.post("/api/chat", json={"message": "please buy something"})
    assert resp.status_code == 200
    body = resp.json()
    assert isinstance(body["message"], str) and body["message"]
    assert body["actions"]["trades"] == [
        {"ticker": "AAPL", "side": "buy", "quantity": 1, "status": "executed", "error": None}
    ]
    portfolio = frozen_client.get("/api/portfolio").json()
    held = {p["ticker"]: p["quantity"] for p in portfolio["positions"]}
    assert held == {"AAPL": 1}
