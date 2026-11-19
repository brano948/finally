"""Watchlist routes."""

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.services.watchlist import add_ticker, list_watchlist, remove_ticker

router = APIRouter(prefix="/api/watchlist")


class AddRequest(BaseModel):
    """Body of POST /api/watchlist."""

    ticker: str


@router.get("")
def get_watchlist(request: Request) -> list[dict]:
    """Watchlist tickers with their latest prices."""
    return list_watchlist(request.app.state.db, request.app.state.cache)


@router.post("")
async def post_watchlist(body: AddRequest, request: Request) -> dict:
    """Add a ticker through the shared service function."""
    state = request.app.state
    return await add_ticker(state.db, state.cache, state.source, body.ticker)


@router.delete("/{ticker}")
async def delete_watchlist(ticker: str, request: Request) -> dict:
    """Remove a ticker through the shared service function."""
    state = request.app.state
    return await remove_ticker(state.db, state.cache, state.source, ticker)
