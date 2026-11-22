"""Strategy chain tests: the real SDK driven over an httpx2 MockTransport, no network."""

import json

import anthropic
import httpx2
import pytest

from app.errors import AppError
from app.llm import client as llm_client
from app.llm.client import ask

ERROR = {"type": "error", "error": {"type": "x", "message": "m"}}
REPLY_JSON = json.dumps({"message": "hi", "trades": [], "watchlist_changes": []})
SECRET = "test-token"


def message(content: list[dict]) -> dict:
    """A Messages API response body."""
    return {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": "m",
        "content": content,
        "stop_reason": "end_turn",
        "stop_sequence": None,
        "usage": {"input_tokens": 1, "output_tokens": 1},
    }


def text(value: str) -> dict:
    return message([{"type": "text", "text": value}])


@pytest.fixture
def gateway(monkeypatch):
    """Install a client whose transport returns queued (status, body) pairs; returns the log."""
    monkeypatch.setenv("ANTHROPIC_MODEL", "model-from-env")

    def install(*responses):
        queue, seen = list(responses), []

        def handler(request):
            seen.append(request)
            status, body = queue.pop(0)
            return httpx2.Response(status, json=body)

        client = anthropic.AsyncAnthropic(
            auth_token=SECRET,
            base_url="http://gateway.test",
            max_retries=0,
            http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(handler)),
        )
        monkeypatch.setattr(llm_client, "make_client", lambda: client)
        return seen

    return install


MESSAGES = [{"role": "user", "content": "hello"}]


async def test_native_200_returns_the_parsed_reply_in_one_request(gateway):
    seen = gateway((200, text(REPLY_JSON)))
    reply = await ask("system", MESSAGES)
    assert reply.message == "hi"
    assert len(seen) == 1


async def test_native_request_sends_the_json_schema_output_format(gateway):
    seen = gateway((200, text(REPLY_JSON)))
    await ask("system", MESSAGES)
    body = json.loads(seen[0].content)
    assert body["output_config"]["format"]["type"] == "json_schema"


async def test_request_uses_bearer_token_and_no_api_key_header(gateway, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "other-key")
    seen = gateway((200, text(REPLY_JSON)))
    await ask("system", MESSAGES)
    assert seen[0].headers["authorization"] == f"Bearer {SECRET}"
    assert "x-api-key" not in seen[0].headers


async def test_model_comes_from_the_environment(gateway):
    seen = gateway((200, text(REPLY_JSON)))
    await ask("system", MESSAGES)
    assert json.loads(seen[0].content)["model"] == "model-from-env"


async def test_401_stops_after_one_request_with_a_fixed_detail(gateway):
    seen = gateway((401, ERROR))
    with pytest.raises(AppError) as info:
        await ask("system", MESSAGES)
    assert info.value.code == "chat_unavailable"
    assert info.value.detail == "AI gateway rejected the token"
    assert SECRET not in info.value.detail
    assert len(seen) == 1


def test_make_client_passes_the_token_explicitly(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_AUTH_TOKEN", SECRET)
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "http://gateway.test")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "other-key")
    client = llm_client.make_client()
    assert client.auth_token == SECRET
    assert client.api_key is None
    assert str(client.base_url).startswith("http://gateway.test")

