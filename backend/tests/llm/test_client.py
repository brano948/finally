"""Reply parsing and fallback order, with a fake SDK client."""

from types import SimpleNamespace as Ns

import pytest

from app.llm import client
from app.llm.client import LLMReplyError, _parse_json


def test_parse_json_plain_and_fenced():
    assert _parse_json('{"message": "hi"}').message == "hi"
    fenced = '```json\n{"message": "hi", "trades": [{"ticker": "AAPL", "side": "buy", "quantity": 2}]}\n```'
    assert _parse_json(fenced).trades[0].quantity == 2


@pytest.mark.parametrize("text", ["no json", '{"trades": []}', '{"message": "x", "trades": [{"ticker": "A", "side": "hold", "quantity": 1}]}'])
def test_parse_json_malformed(text):
    with pytest.raises(LLMReplyError):
        _parse_json(text)


class FakeMessages:
    def __init__(self, responses):
        self.responses, self.calls = list(responses), []

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        item = self.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def _setup(monkeypatch, responses):
    fake = FakeMessages(responses)
    monkeypatch.setattr(client, "load_config", lambda: "test-model")
    monkeypatch.setattr(client, "AsyncAnthropic", lambda: Ns(messages=fake))
    return fake


def _text(t):
    return Ns(content=[Ns(type="text", text=t)])


async def test_forced_tool_path(monkeypatch):
    tool = Ns(content=[Ns(type="tool_use", input={"message": "done"})])
    fake = _setup(monkeypatch, [tool])
    assert (await client.ask("sys", [])).message == "done"
    assert fake.calls[0]["model"] == "test-model"
    assert fake.calls[0]["tool_choice"] == {"type": "tool", "name": "respond"}


async def test_falls_back_to_json_text_with_retry(monkeypatch):
    fake = _setup(monkeypatch, [RuntimeError("no tools"), _text("oops"), _text('{"message": "ok"}')])
    assert (await client.ask("sys", [])).message == "ok"
    assert len(fake.calls) == 3


async def test_json_text_gives_up_after_one_retry(monkeypatch):
    _setup(monkeypatch, [RuntimeError("no tools"), _text("bad"), _text("bad")])
    with pytest.raises(LLMReplyError):
        await client.ask("sys", [])
