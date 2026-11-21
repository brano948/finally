"""Deterministic mock reply rules (CHAT-07)."""

from app.llm.mock import mock_reply


def test_buy_returns_one_aapl_buy():
    """A message containing buy yields a single buy of 1 AAPL and no watchlist changes."""
    reply = mock_reply("please buy something")
    assert len(reply.trades) == 1
    trade = reply.trades[0]
    assert (trade.ticker, trade.side, trade.quantity) == ("AAPL", "buy", 1)
    assert reply.watchlist_changes == []
