"""Portfolio routes: summary, trade, history."""

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.services import portfolio as svc

router = APIRouter(prefix="/api/portfolio", tags=["portfolio"])


class TradeRequest(BaseModel):
    """Body for POST /api/portfolio/trade; validated by the service for the error contract."""

    ticker: str
    quantity: float
    side: str


@router.get("")
async def get_portfolio(request: Request) -> dict:
    """Cash, total value, unrealized P&L and positions."""
    return svc.get_portfolio(request.app.state.cache)


@router.post("/trade")
async def trade(body: TradeRequest, request: Request) -> dict:
    """Execute a market order at the current cached price."""
    state = request.app.state
    return await svc.execute_trade(state.cache, state.source, body.ticker, body.side, body.quantity)


@router.post("/reset")
async def reset(request: Request) -> dict:
    """Reset cash, positions, trades, snapshots, chat and the default watchlist."""
    await svc.reset(request.app.state.source)
    return {"status": "reset"}


@router.get("/history")
async def history() -> list[dict]:
    """Portfolio value snapshots from the last 24 hours."""
    return svc.get_history()
