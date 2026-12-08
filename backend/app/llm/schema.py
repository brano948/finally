"""Structured reply the LLM returns: message plus optional trades and watchlist changes."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class TradeIn(BaseModel):
    """One trade the model asks for; value rules are enforced by the trade service."""

    ticker: str
    side: Literal["buy", "sell"]
    quantity: float = Field(allow_inf_nan=False)

    @field_validator("side", mode="before")
    @classmethod
    def lower_side(cls, value):
        """Accept Buy or SELL by lower-casing; other values pass through to be rejected."""
        return value.lower() if isinstance(value, str) else value


class WatchChangeIn(BaseModel):
    """One watchlist change the model asks for."""

    ticker: str
    action: Literal["add", "remove"]

    @field_validator("action", mode="before")
    @classmethod
    def lower_action(cls, value):
        """Accept ADD or Remove by lower-casing; other values pass through to be rejected."""
        return value.lower() if isinstance(value, str) else value


class LlmReply(BaseModel):
    """Complete reply: message text and the actions to auto-execute."""

    message: str
    trades: list[TradeIn] = Field(default_factory=list)
    watchlist_changes: list[WatchChangeIn] = Field(default_factory=list)

    @field_validator("trades", "watchlist_changes", mode="before")
    @classmethod
    def null_to_empty(cls, value):
        """A null list from a text-mode model means no actions."""
        return [] if value is None else value
