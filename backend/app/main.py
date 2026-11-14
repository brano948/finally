"""FastAPI application: lifespan, routers and static frontend."""

import asyncio
import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI

from app.market import PriceCache, create_market_data_source, create_stream_router
from app.routes import chat, health, portfolio, watchlist
from app.routes.errors import register_error_handlers
from app.routes.static import mount_static
from app.services.portfolio import snapshot_loop
from app.services.tracking import tracked_tickers
from db import init_db

logger = logging.getLogger(__name__)

BACKEND_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = Path(os.environ.get("STATIC_DIR") or BACKEND_DIR.parent / "frontend" / "out")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Init the database and start market data; stop the source on shutdown."""
    init_db()
    await app.state.source.start(tracked_tickers())
    snapshots = asyncio.create_task(snapshot_loop(app.state.cache))
    try:
        yield
    finally:
        snapshots.cancel()
        await app.state.source.stop()


def create_app() -> FastAPI:
    """Build the app. The static catch-all is added last so /api routes win."""
    app = FastAPI(title="FinAlly", lifespan=lifespan)
    app.state.cache = PriceCache()
    app.state.source = create_market_data_source(app.state.cache)
    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(portfolio.router)
    app.include_router(watchlist.router)
    app.include_router(chat.router)
    app.include_router(create_stream_router(app.state.cache, app.state.source))
    mount_static(app, STATIC_DIR)
    return app


app = create_app()
