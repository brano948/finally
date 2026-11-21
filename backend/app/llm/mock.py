"""Deterministic mock replies for LLM_MOCK=true (tests and demos without an API key)."""

from app.llm.schema import LlmReply, TradeIn

FIXED_REPLY = (
    "I am FinAlly, your AI trading assistant. I can analyse your portfolio, "
    "buy and sell shares, and manage your watchlist."
)


def mock_reply(text: str) -> LlmReply:
    """Return the mock reply for a user message."""
    if "buy" in text.lower():
        trade = TradeIn(ticker="AAPL", side="buy", quantity=1)
        return LlmReply(message="Buying 1 AAPL for you.", trades=[trade])
    return LlmReply(message=FIXED_REPLY)
