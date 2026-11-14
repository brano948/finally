"""handle_chat against a temp database with the simulator source."""

import pytest

from app.llm import LLMConfigError, chat, handle_chat
from app.llm.client import LLMReplyError
from app.llm.schemas import LLMReply
from app.market import PriceCache
from app.market.simulator import SimulatorDataSource
from db.init import init_db
from db.queries import get_cash, list_chat, list_positions, list_watchlist


@pytest.fixture
async def market(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "t.db"))
    monkeypatch.setenv("LLM_MOCK", "true")
    init_db()
    cache = PriceCache()
    source = SimulatorDataSource(cache)
    await source.start(list_watchlist())
    yield cache, source
    await source.stop()


def _fake_reply(monkeypatch, reply=None, error=None):
    async def fake(message, cache):
        if error:
            raise error
        return reply
    monkeypatch.setattr(chat, "_get_reply", fake)


async def test_mock_buy_executes_and_stores(market):
    cache, source = market
    result = await handle_chat("buy something", cache, source)
    assert result["actions"]["trades"][0]["status"] == "executed"
    assert [p["ticker"] for p in list_positions()] == ["AAPL"]
    stored = list_chat()
    assert [m["role"] for m in stored] == ["user", "assistant"]
    assert stored[1]["actions"] == result["actions"]


async def test_mock_add_and_duplicate(market):
    cache, source = market
    added = await handle_chat("add PYPL", cache, source)
    assert added["actions"]["watchlist_changes"][0]["status"] == "executed"
    dup = await handle_chat("add PYPL", cache, source)
    change = dup["actions"]["watchlist_changes"][0]
    assert change["status"] == "failed" and change["error"]


async def test_failed_trade_does_not_stop_others(market, monkeypatch):
    cache, source = market
    _fake_reply(monkeypatch, LLMReply.model_validate({
        "message": "ok",
        "trades": [
            {"ticker": "AAPL", "side": "buy", "quantity": 1_000_000},
            {"ticker": "MSFT", "side": "buy", "quantity": 1},
        ],
    }))
    trades = (await handle_chat("x", cache, source))["actions"]["trades"]
    assert [t["status"] for t in trades] == ["failed", "executed"]
    assert trades[0]["error"]
    assert get_cash() < 10000


async def test_unreadable_reply_takes_no_action(market, monkeypatch):
    cache, source = market
    _fake_reply(monkeypatch, error=LLMReplyError("bad"))
    result = await handle_chat("x", cache, source)
    assert result["message"] == chat.UNREADABLE
    assert result["actions"] == {"trades": [], "watchlist_changes": []}


async def test_missing_config_raises(market, monkeypatch):
    cache, source = market
    monkeypatch.setenv("LLM_MOCK", "false")
    monkeypatch.setattr("app.llm.client.load_dotenv", lambda *a: None)
    for name in ("ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL", "ANTHROPIC_MODEL"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(LLMConfigError, match="ANTHROPIC_AUTH_TOKEN"):
        await handle_chat("hello", cache, source)
    assert list_chat() == []
