"""HTTP contract tests for /api/chat."""

from app.errors import AppError
from app.services import chat as chat_service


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


def position_count(client) -> int:
    return client.app.state.db.query_one("SELECT COUNT(*) FROM positions")[0]


def test_missing_token_returns_503_and_changes_nothing(frozen_client):
    resp = frozen_client.post("/api/chat", json={"message": "buy"})
    assert resp.status_code == 503
    assert resp.json()["error"] == "chat_unavailable"
    assert "ANTHROPIC_AUTH_TOKEN" in resp.json()["detail"]
    assert chat_count(frozen_client) == 0
    assert position_count(frozen_client) == 0


def test_detail_names_missing_variables_without_echoing_values(frozen_client, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_AUTH_TOKEN", "sentinel-secret-value")
    resp = frozen_client.post("/api/chat", json={"message": "hi"})
    detail = resp.json()["detail"]
    assert resp.status_code == 503
    assert "ANTHROPIC_BASE_URL, ANTHROPIC_MODEL" in detail
    assert "ANTHROPIC_AUTH_TOKEN" not in detail
    assert "sentinel-secret-value" not in detail


def test_configured_gateway_failure_stores_nothing(frozen_client, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_AUTH_TOKEN", "t")
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "http://gateway.invalid")
    monkeypatch.setenv("ANTHROPIC_MODEL", "m")

    async def failing_ask(system, messages):
        raise AppError("chat_unavailable", "AI service unavailable, try again")

    monkeypatch.setattr(chat_service, "ask", failing_ask)
    resp = frozen_client.post("/api/chat", json={"message": "buy"})
    assert resp.status_code == 503
    assert resp.json()["detail"] == "AI service unavailable, try again"
    assert chat_count(frozen_client) == 0
    assert position_count(frozen_client) == 0


def test_health_and_trade_work_without_a_token(frozen_client):
    assert frozen_client.get("/api/health").status_code == 200
    trade = {"ticker": "AAPL", "quantity": 1, "side": "buy"}
    assert frozen_client.post("/api/portfolio/trade", json=trade).status_code == 200
