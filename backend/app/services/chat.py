"""Chat flow: reply, run actions through the shared services, store both messages.

Rule: inside a `db.write()` block every read goes through the yielded conn.
"""

import asyncio
import json

from app.config import DEFAULT_USER, llm_mock
from app.db import Database
from app.db.database import new_id, now
from app.llm.mock import mock_reply
from app.llm.schema import LlmReply
from app.market import MarketDataSource, PriceCache
from app.services.portfolio import execute_trade


async def run_actions(db: Database, cache: PriceCache, source: MarketDataSource, reply: LlmReply):
    """Execute the reply's trades through the shared trade service."""
    trades = []
    for t in reply.trades:
        await execute_trade(db, cache, source, t.ticker, t.quantity, t.side)
        trades.append(
            {
                "ticker": t.ticker,
                "side": t.side,
                "quantity": t.quantity,
                "status": "executed",
                "error": None,
            }
        )
    return {"trades": trades, "watchlist_changes": []}


async def store(db: Database, user_text: str, reply_text: str, actions: dict) -> None:
    """Write the user row, then the assistant row, in one write block."""
    sql = (
        "INSERT INTO chat_messages (id, user_id, role, content, actions, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)"
    )
    async with db.write() as conn:
        conn.execute(sql, (new_id(), DEFAULT_USER, "user", user_text, None, now()))
        conn.execute(
            sql, (new_id(), DEFAULT_USER, "assistant", reply_text, json.dumps(actions), now())
        )


async def handle(
    db: Database,
    cache: PriceCache,
    source: MarketDataSource,
    message: str,
    lock: asyncio.Lock,
) -> dict:
    """Answer one chat message while holding the chat lock for the whole run."""
    async with lock:
        reply = mock_reply(message) if llm_mock() else None
        actions = await run_actions(db, cache, source, reply)
        await store(db, message, reply.message, actions)
        return {"message": reply.message, "actions": actions}
