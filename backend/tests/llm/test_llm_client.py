"""Strategy chain tests: the real SDK driven over an httpx2 MockTransport, no network."""

import json
import logging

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


TOOL_USE = message(
    [{"type": "tool_use", "id": "t1", "name": "respond", "input": {"message": "from tool"}}]
)
NO_BLOCKS = message([])
BAD_TEXT = text("SECRET-MALFORMED-TEXT")


async def test_native_400_falls_back_to_the_forced_tool(gateway):
    seen = gateway((400, ERROR), (200, TOOL_USE))
    reply = await ask("system", MESSAGES)
    assert reply.message == "from tool"
    assert len(seen) == 2
    body = json.loads(seen[1].content)
    assert body["tools"][0]["name"] == "respond"
    assert body["tool_choice"] == {"type": "tool", "name": "respond"}


@pytest.mark.parametrize("status", [404, 422])
async def test_native_404_and_422_also_advance(gateway, status):
    seen = gateway((status, ERROR), (200, TOOL_USE))
    assert (await ask("system", MESSAGES)).message == "from tool"
    assert len(seen) == 2


async def test_native_with_no_text_block_advances_to_the_tool(gateway):
    seen = gateway((200, NO_BLOCKS), (200, TOOL_USE))
    assert (await ask("system", MESSAGES)).message == "from tool"
    assert len(seen) == 2


async def test_tool_without_a_tool_use_block_advances_to_json_text(gateway):
    seen = gateway((400, ERROR), (200, NO_BLOCKS), (200, text(REPLY_JSON)))
    assert (await ask("system", MESSAGES)).message == "hi"
    assert len(seen) == 3
    assert "tools" not in json.loads(seen[2].content)


async def test_json_text_retries_once_with_a_correction(gateway):
    seen = gateway((400, ERROR), (400, ERROR), (200, BAD_TEXT), (200, text(REPLY_JSON)))
    assert (await ask("system", MESSAGES)).message == "hi"
    assert len(seen) == 4
    retry = json.loads(seen[3].content)["messages"]
    assert retry[-2]["role"] == "assistant"
    assert retry[-1]["role"] == "user"


@pytest.mark.parametrize("status", [401, 403])
async def test_auth_failures_stop_after_one_request(gateway, status):
    seen = gateway((status, ERROR), (200, text(REPLY_JSON)))
    with pytest.raises(AppError) as info:
        await ask("system", MESSAGES)
    assert info.value.detail == "AI gateway rejected the token"
    assert len(seen) == 1


@pytest.mark.parametrize("status", [429, 500, 529])
async def test_overload_and_server_errors_stop_after_one_request(gateway, status):
    seen = gateway((status, ERROR), (200, text(REPLY_JSON)))
    with pytest.raises(AppError) as info:
        await ask("system", MESSAGES)
    assert info.value.code == "chat_unavailable"
    assert info.value.detail == "AI service unavailable, try again"
    assert len(seen) == 1


async def test_connection_failure_stops_after_one_request(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_MODEL", "m")
    seen = []

    def handler(request):
        seen.append(request)
        raise httpx2.ConnectError("refused", request=request)

    client = anthropic.AsyncAnthropic(
        auth_token=SECRET,
        base_url="http://gateway.test",
        max_retries=0,
        http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(handler)),
    )
    monkeypatch.setattr(llm_client, "make_client", lambda: client)
    with pytest.raises(AppError) as info:
        await ask("system", MESSAGES)
    assert info.value.detail == "AI service unavailable, try again"
    assert len(seen) == 1


async def test_all_strategies_malformed_gives_503_after_four_requests(gateway):
    seen = gateway(*(4 * [(200, BAD_TEXT)]))
    with pytest.raises(AppError) as info:
        await ask("system", MESSAGES)
    assert info.value.code == "chat_unavailable"
    assert info.value.detail == "the AI model did not return a usable reply"
    assert "SECRET-MALFORMED-TEXT" not in info.value.detail
    assert len(seen) == 4


@pytest.mark.parametrize(
    ("responses", "winner"),
    [
        ([(200, text(REPLY_JSON))], "native"),
        ([(400, ERROR), (200, TOOL_USE)], "forced_tool"),
        ([(400, ERROR), (400, ERROR), (200, text(REPLY_JSON))], "json_text"),
    ],
)
async def test_the_winning_strategy_is_logged_once(gateway, caplog, responses, winner):
    caplog.set_level(logging.INFO, logger="app.llm.client")
    gateway(*responses)
    await ask("system", MESSAGES)
    lines = [r.getMessage() for r in caplog.records if "LLM reply via" in r.getMessage()]
    assert lines == [f"LLM reply via strategy {winner}"]


async def test_failure_logs_carry_only_class_and_status(gateway, caplog):
    caplog.set_level(logging.INFO, logger="app.llm.client")
    gateway((401, ERROR))
    with pytest.raises(AppError):
        await ask("system", MESSAGES)
    logged = " ".join(r.getMessage() for r in caplog.records)
    assert "status 401" in logged
    assert SECRET not in logged
