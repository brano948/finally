"""Deterministic mock reply rules (CHAT-07)."""

import os

import pytest

from app.config import llm_mock
from app.llm.mock import FIXED_REPLY, mock_reply

LLM_ENV = [
    "ANTHROPIC_AUTH_TOKEN",
    "ANTHROPIC_API_KEY",
    "ANTHROPIC_BASE_URL",
    "ANTHROPIC_MODEL",
    "LLM_MOCK",
]


def test_buy_returns_one_aapl_buy():
    """A message containing buy yields a single buy of 1 AAPL and no watchlist changes."""
    reply = mock_reply("please buy something")
    assert len(reply.trades) == 1
    trade = reply.trades[0]
    assert (trade.ticker, trade.side, trade.quantity) == ("AAPL", "buy", 1)
    assert reply.watchlist_changes == []


def watch_adds(text):
    return [(c.ticker, c.action) for c in mock_reply(text).watchlist_changes]


def test_buy_wins_over_add():
    """When both words appear the buy rule wins and nothing is added."""
    reply = mock_reply("buy and add msft")
    assert [(t.ticker, t.side, t.quantity) for t in reply.trades] == [("AAPL", "buy", 1)]
    assert reply.watchlist_changes == []


def test_buy_is_case_insensitive():
    assert len(mock_reply("BUY now").trades) == 1
    assert len(mock_reply("Buy").trades) == 1


@pytest.mark.parametrize(
    "text, ticker",
    [("add pypl", "PYPL"), ("ADD pypl please", "PYPL"), ("add msft!", "MSFT"), ("add brk.b", "BRK.B")],
)
def test_add_returns_uppercased_token(text, ticker):
    assert watch_adds(text) == [(ticker, "add")]
    assert mock_reply(text).trades == []


def test_add_strips_trailing_punctuation():
    """A trailing full stop or comma is not part of the ticker."""
    assert watch_adds("please add PYPL.") == [("PYPL", "add")]
    assert watch_adds("add pypl, then msft") == [("PYPL", "add")]


@pytest.mark.parametrize(
    "text",
    ["address", "adds pypl", "add pypl2", "add ABCDEFG", "add 123", "add", "add-pypl", "my address pypl"],
)
def test_non_matching_inputs_return_fixed_reply(text):
    reply = mock_reply(text)
    assert reply.message == FIXED_REPLY
    assert reply.trades == [] and reply.watchlist_changes == []


def test_whole_word_add_after_prefix():
    """A hyphen is a word boundary, so re-add pypl adds PYPL."""
    assert watch_adds("re-add pypl") == [("PYPL", "add")]


def test_kelvin_sign_is_not_a_ticker_letter():
    """re.ASCII stops U+212A (Kelvin sign) from matching [A-Z] under IGNORECASE."""
    assert mock_reply("add \u212aO").message == FIXED_REPLY


@pytest.mark.parametrize("text", ["", "   ", "\n\t"])
def test_empty_and_blank_return_fixed_reply(text):
    assert mock_reply(text).message == FIXED_REPLY


def test_buyer_triggers_buy_literal_substring():
    """Assumption A7: the spec says containing buy, so buyer and buyback also buy."""
    assert len(mock_reply("buyer").trades) == 1
    assert len(mock_reply("buyback").trades) == 1


def test_llm_mock_reads_env_at_call_time(monkeypatch):
    assert llm_mock() is False
    for value, expected in [("TRUE", True), ("true", True), ("false", False), ("1", False)]:
        monkeypatch.setenv("LLM_MOCK", value)
        assert llm_mock() is expected


def test_env_is_cleared_for_every_test():
    """The autouse fixture removes the LLM variables a developer .env may set."""
    assert not any(name in os.environ for name in LLM_ENV)
