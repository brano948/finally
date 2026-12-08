"""Chat flow: reply, run actions through the shared services, store both messages.

Rule: inside a `db.write()` block every read goes through the yielded conn.
"""

import asyncio
import json

from app.config import DEFAULT_USER, llm_mock
from app.db import Database
from app.db.database import new_id, now
from app.errors import AppError
from app.llm.client import ask, check_configured
from app.llm.mock import mock_reply
from app.llm.schema import LlmReply
from app.market import MarketDataSource, PriceCache
from app.services.portfolio import execute_trade, get_portfolio
from app.services.watchlist import add_ticker, list_watchlist, remove_ticker

INSERT_SQL = (
    "INSERT INTO chat_messages (id, user_id, role, content, actions, created_at) "
    "VALUES (?, ?, ?, ?, ?, ?)"
)


async def attempt(call) -> dict:
    """Await one action; an AppError becomes a failed status with its detail."""
    try:
        await call
    except AppError as exc:
        return {"status": "failed", "error": exc.detail}
    return {"status": "executed", "error": None}


async def run_actions(
    db: Database, cache: PriceCache, source: MarketDataSource, reply: LlmReply
) -> dict:
    """Run each trade, then each watchlist change, alone; one failure never stops the rest."""
    trades = []
    for t in reply.trades:
        outcome = await attempt(execute_trade(db, cache, source, t.ticker, t.quantity, t.side))
        trades.append({"ticker": t.ticker, "side": t.side, "quantity": t.quantity, **outcome})
    changes = []
    for c in reply.watchlist_changes:
        change = add_ticker if c.action == "add" else remove_ticker
        outcome = await attempt(change(db, cache, source, c.ticker))
        changes.append({"ticker": c.ticker, "action": c.action, **outcome})
    return {"trades": trades, "watchlist_changes": changes}


def recent_history(db: Database) -> list[dict]:
    """The last 20 stored messages as role and content, oldest first."""
    rows = db.query(
        "SELECT role, content FROM chat_messages WHERE user_id = ? "
        "ORDER BY created_at DESC, rowid DESC LIMIT 20",
        (DEFAULT_USER,),
    )
    return [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]


def build_context(db: Database, cache: PriceCache) -> str:
    """JSON portfolio and watchlist snapshot for the model."""
    portfolio = get_portfolio(db, cache)
    watchlist = [
        {
            "ticker": w["ticker"],
            "price": w["price"],
            "daily_change_percent": w["daily_change_percent"],
        }
        for w in list_watchlist(db, cache)
    ]
    return json.dumps({**portfolio, "watchlist": watchlist})


def list_history(db: Database) -> list[dict]:
    """Every stored message oldest first, with the actions JSON parsed."""
    rows = db.query(
        "SELECT id, role, content, actions, created_at FROM chat_messages "
        "WHERE user_id = ? ORDER BY created_at, rowid",
        (DEFAULT_USER,),
    )
    return [
        {**dict(r), "actions": json.loads(r["actions"]) if r["actions"] else None} for r in rows
    ]


async def store(db: Database, user_text: str, reply_text: str, actions: dict) -> None:
    """Write the user row, then the assistant row, in one write block."""
    async with db.write() as conn:
        conn.execute(INSERT_SQL, (new_id(), DEFAULT_USER, "user", user_text, None, now()))
        conn.execute(
            INSERT_SQL,
            (new_id(), DEFAULT_USER, "assistant", reply_text, json.dumps(actions), now()),
        )


SYSTEM_PROMPT = (
    "You are FinAlly, an AI trading assistant inside a simulated trading workstation. "
    "Analyze the portfolio, suggest trades with reasoning, execute trades when the user asks "
    "or agrees, and manage the watchlist proactively. Be concise and data-driven. "
    "Reply only as JSON matching the schema: message, trades (ticker, side, quantity) and "
    "watchlist_changes (ticker, action). Trades fill at the current price."
)


async def get_reply(db: Database, cache: PriceCache, message: str) -> LlmReply:
    """The mock reply, or the model reply; a 503 is raised before anything is stored or run."""
    if llm_mock():
        return mock_reply(message)
    check_configured()
    text = f"Portfolio context: {build_context(db, cache)}\n\n{message}"
    return await ask(SYSTEM_PROMPT, [*recent_history(db), {"role": "user", "content": text}])


async def handle(
    db: Database,
    cache: PriceCache,
    source: MarketDataSource,
    message: str,
    lock: asyncio.Lock,
) -> dict:
    """Answer one chat message while holding the chat lock for the whole run."""
    async with lock:
        reply = await get_reply(db, cache, message)
        actions = await run_actions(db, cache, source, reply)
        await store(db, message, reply.message, actions)
        return {"message": reply.message, "actions": actions}
