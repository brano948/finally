"""Structured reply the LLM returns: message plus optional trades and watchlist changes."""

from typing import Literal

from pydantic import BaseModel, Field


class TradeIn(BaseModel):
    """One trade the model asks for; value rules are enforced by the trade service."""

    ticker: str
    side: Literal["buy", "sell"]
    quantity: float


class WatchChangeIn(BaseModel):
    """One watchlist change the model asks for."""

    ticker: str
    action: Literal["add", "remove"]


class LlmReply(BaseModel):
    """Complete reply: message text and the actions to auto-execute."""

    message: str
    trades: list[TradeIn] = Field(default_factory=list)
    watchlist_changes: list[WatchChangeIn] = Field(default_factory=list)
