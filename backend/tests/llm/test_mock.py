import pytest

from app.llm.mock import DEFAULT_TEXT, mock_reply


def test_buy_returns_one_aapl():
    reply = mock_reply("Please BUY something")
    assert [t.model_dump() for t in reply.trades] == [
        {"ticker": "AAPL", "side": "buy", "quantity": 1}
    ]
    assert reply.watchlist_changes == []


def test_buy_wins_over_add():
    reply = mock_reply("add pypl and buy it")
    assert len(reply.trades) == 1
    assert reply.watchlist_changes == []


@pytest.mark.parametrize("text,ticker", [
    ("add pypl", "PYPL"),
    ("Please ADD brk-b to my list", "BRK-B"),
    ("add v", "V"),
    ("add BRK.B", "BRK.B"),
])
def test_add_ticker(text, ticker):
    reply = mock_reply(text)
    assert reply.trades == []
    assert [(c.ticker, c.action) for c in reply.watchlist_changes] == [(ticker, "add")]


@pytest.mark.parametrize("text", [
    "what is my address", "add", "add toolongticker", "nothing to see", "padd aapl",
])
def test_fixed_reply(text):
    reply = mock_reply(text)
    assert reply.message == DEFAULT_TEXT
    assert reply.trades == [] and reply.watchlist_changes == []
