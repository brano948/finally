"""Portfolio routes."""

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.services.portfolio import execute_trade, get_portfolio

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


@router.post("/trade")
async def trade(body: TradeRequest, request: Request) -> dict:
    """Execute a market order through the shared service function."""
    state = request.app.state
    return await execute_trade(
        state.db, state.cache, state.source, body.ticker, body.quantity, body.side
    )
