"""Chat orchestration: context, LLM call, action execution, persistence."""

import logging
import os

from app.llm.client import LLMReplyError, ask, load_config
from app.llm.mock import mock_reply
from app.llm.prompt import system_prompt
from app.llm.schemas import LLMReply
from app.services.errors import ApiError
from app.services.portfolio import execute_trade, get_portfolio
from app.services.watchlist import add_watchlist_ticker, get_watchlist, remove_watchlist_ticker
from db import add_chat_message, get_chat_history

log = logging.getLogger(__name__)
HISTORY_LIMIT = 20
UNREADABLE = "Sorry, the assistant reply could not be read. No actions were taken."


def _status(error: ApiError | None) -> dict:
    return {"status": "failed", "error": error.detail} if error else {"status": "executed", "error": None}


async def _run_trade(cache, source, trade) -> dict:
    out = {"ticker": trade.ticker, "side": trade.side, "quantity": trade.quantity}
    try:
        await execute_trade(cache, source, trade.ticker, trade.side, trade.quantity)
        return out | _status(None)
    except ApiError as exc:
        return out | _status(exc)


async def _run_watchlist(cache, source, change) -> dict:
    out = {"ticker": change.ticker, "action": change.action}
    fn = add_watchlist_ticker if change.action == "add" else remove_watchlist_ticker
    try:
        await fn(cache, source, change.ticker)
        return out | _status(None)
    except ApiError as exc:
        return out | _status(exc)


async def _execute(cache, source, reply: LLMReply) -> dict:
    """Run every action; a failure never stops the others."""
    trades = [await _run_trade(cache, source, t) for t in reply.trades]
    changes = [await _run_watchlist(cache, source, c) for c in reply.watchlist_changes]
    return {"trades": trades, "watchlist_changes": changes}


def _llm_messages(message: str) -> list[dict]:
    history = [{"role": m["role"], "content": m["content"]} for m in get_chat_history(HISTORY_LIMIT)]
    return history + [{"role": "user", "content": message}]


async def _get_reply(message: str, cache) -> LLMReply:
    if os.environ.get("LLM_MOCK", "").lower() == "true":
        return mock_reply(message)
    load_config()
    system = system_prompt(get_portfolio(cache), get_watchlist(cache))
    return await ask(system, _llm_messages(message))


async def handle_chat(message: str, cache, source) -> dict:
    """Process one user message and return {"message", "actions"}.

    Raises LLMConfigError when the real LLM is not configured.
    """
    try:
        reply = await _get_reply(message, cache)
    except LLMReplyError as exc:
        log.warning("Unreadable LLM reply: %s", exc)
        reply = LLMReply(message=UNREADABLE)
    actions = await _execute(cache, source, reply)
    await add_chat_message("user", message)
    await add_chat_message("assistant", reply.message, actions)
    return {"message": reply.message, "actions": actions}
