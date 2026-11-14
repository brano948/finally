"""Watchlist routes."""

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.services import watchlist as svc

router = APIRouter(prefix="/api/watchlist", tags=["watchlist"])


class WatchlistAdd(BaseModel):
    """Body for POST /api/watchlist."""

    ticker: str


@router.get("")
async def list_watchlist(request: Request) -> list[dict]:
    """Watchlist tickers with latest prices."""
    return svc.get_watchlist(request.app.state.cache)


@router.post("")
async def add(body: WatchlistAdd, request: Request) -> dict:
    """Add a ticker to the watchlist."""
    state = request.app.state
    return await svc.add_watchlist_ticker(state.cache, state.source, body.ticker)


@router.delete("/{ticker}")
async def remove(ticker: str, request: Request) -> dict:
    """Remove a ticker from the watchlist."""
    state = request.app.state
    return await svc.remove_watchlist_ticker(state.cache, state.source, ticker)
