"""Deterministic mock replies for LLM_MOCK=true (tests and demos without an API key)."""

import re

from app.llm.schema import LlmReply, TradeIn, WatchChangeIn

FIXED_REPLY = (
    "I am FinAlly, your AI trading assistant. I can analyse your portfolio, "
    "buy and sell shares, and manage your watchlist."
)

# ASCII flag keeps the Kelvin sign and long s from matching [A-Z] under IGNORECASE.
ADD_RE = re.compile(r"\badd\s+([A-Z][A-Z.\-]{0,4})\b", re.IGNORECASE | re.ASCII)


def mock_reply(text: str) -> LlmReply:
    """Return the mock reply: buy wins, then add TICKER, else the fixed text."""
    if "buy" in text.lower():
        trade = TradeIn(ticker="AAPL", side="buy", quantity=1)
        return LlmReply(message="Buying 1 AAPL for you.", trades=[trade])
    match = ADD_RE.search(text)
    if match:
        ticker = match.group(1).upper()
        change = WatchChangeIn(ticker=ticker, action="add")
        return LlmReply(message=f"Adding {ticker} to your watchlist.", watchlist_changes=[change])
    return LlmReply(message=FIXED_REPLY)
