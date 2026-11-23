"""Portfolio routes."""

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.services.portfolio import execute_trade, get_history, get_portfolio
from app.services.reset import reset_portfolio

router = APIRouter(prefix="/api/portfolio")


class TradeRequest(BaseModel):
    """Body of POST /api/portfolio/trade."""

    ticker: str
    quantity: float
    side: str


@router.get("")
async def portfolio(request: Request) -> dict:
    """Cash, total value, unrealized P&L and positions."""
    return get_portfolio(request.app.state.db, request.app.state.cache)


@router.get("/history")
async def history(request: Request) -> list[dict]:
    """Portfolio value snapshots from the last 24 hours, oldest first."""
    return get_history(request.app.state.db)


@router.post("/trade")
async def trade(body: TradeRequest, request: Request) -> dict:
    """Execute a market order through the shared service function."""
    state = request.app.state
    return await execute_trade(
        state.db, state.cache, state.source, body.ticker, body.quantity, body.side
    )


@router.post("/reset")
async def post_reset(request: Request) -> dict:
    """Return the account to its starting state; waits for any in-flight chat turn."""
    state = request.app.state
    async with state.chat_lock:
        return await reset_portfolio(state.db, state.source)
