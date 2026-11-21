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


def chat_count(client) -> int:
    return client.app.state.db.query_one("SELECT COUNT(*) FROM chat_messages")[0]


def test_blank_message_is_rejected_and_stores_nothing(frozen_client, monkeypatch):
    monkeypatch.setenv("LLM_MOCK", "true")
    resp = frozen_client.post("/api/chat", json={"message": "   "})
    assert resp.status_code == 400
    assert resp.json()["error"] == "invalid_request"
    assert chat_count(frozen_client) == 0


def test_message_over_2000_characters_is_rejected(frozen_client, monkeypatch):
    monkeypatch.setenv("LLM_MOCK", "true")
    resp = frozen_client.post("/api/chat", json={"message": "x" * 2001})
    assert resp.status_code == 400
    assert resp.json()["error"] == "invalid_request"


def test_message_of_exactly_2000_characters_is_accepted(frozen_client, monkeypatch):
    monkeypatch.setenv("LLM_MOCK", "true")
    resp = frozen_client.post("/api/chat", json={"message": "x" * 2000})
    assert resp.status_code == 200


def test_history_is_empty_on_fresh_database(frozen_client):
    resp = frozen_client.get("/api/chat")
    assert resp.status_code == 200
    assert resp.json() == []


def test_history_lists_user_then_assistant(frozen_client, monkeypatch):
    monkeypatch.setenv("LLM_MOCK", "true")
    frozen_client.post("/api/chat", json={"message": "hello"})
    rows = frozen_client.get("/api/chat").json()
    assert [r["role"] for r in rows] == ["user", "assistant"]
    assert rows[0]["content"] == "hello"
    assert rows[0]["actions"] is None
    assert rows[1]["actions"] == {"trades": [], "watchlist_changes": []}
    assert set(rows[0]) == {"id", "role", "content", "actions", "created_at"}
