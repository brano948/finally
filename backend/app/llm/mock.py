"""Deterministic mock replies for LLM_MOCK=true (tests, CI, no-key development)."""

import re

from app.llm.schemas import LLMReply, TradeRequest, WatchlistChange

_BUY = re.compile(r"buy", re.IGNORECASE)
_ADD = re.compile(r"\badd\s+([A-Za-z.\-]{1,5})(?![A-Za-z.\-])", re.IGNORECASE)

DEFAULT_TEXT = "This is a mock reply from FinAlly. Ask me about your portfolio."


def mock_reply(message: str) -> LLMReply:
    """Return the fixed reply for `message`: buy first, then watchlist add, then text."""
    if _BUY.search(message):
        return LLMReply(
            message="Buying 1 share of AAPL.",
            trades=[TradeRequest(ticker="AAPL", side="buy", quantity=1)],
        )
    if match := _ADD.search(message):
        ticker = match.group(1).upper()
        return LLMReply(
            message=f"Adding {ticker} to your watchlist.",
            watchlist_changes=[WatchlistChange(ticker=ticker, action="add")],
        )
    return LLMReply(message=DEFAULT_TEXT)
