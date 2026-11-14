"""System prompt and context rendering for the FinAlly assistant."""

import json

from app.llm.schemas import LLMReply

SYSTEM = """You are FinAlly, an AI trading assistant inside a simulated trading workstation.
- Analyze portfolio composition, risk concentration and P&L.
- Suggest trades with reasoning. Execute trades when the user asks or agrees.
- Manage the watchlist proactively.
- Be concise and data-driven.
- Trades are market orders filled at the current server price; never include a price.
- Always respond with valid JSON only, matching this JSON schema:
{schema}
"""


def system_prompt(portfolio: dict, watchlist: list[dict]) -> str:
    """Return the system message including the live portfolio context."""
    schema = json.dumps(LLMReply.model_json_schema())
    context = json.dumps({"portfolio": portfolio, "watchlist": watchlist})
    return SYSTEM.format(schema=schema) + "\nCurrent state (JSON):\n" + context
