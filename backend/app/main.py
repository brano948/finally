"""FastAPI app: lifespan wiring and the health route."""

import asyncio
import logging
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI

from app.config import db_path, static_dir
from app.db import Database
from app.errors import register_handlers
from app.frontend import mount_frontend
from app.market import PriceCache, create_market_data_source, create_stream_router
from app.routes import chat, health, portfolio, watchlist
from app.services import snapshots
from app.services.tracking import wanted_tickers

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Start the market source and snapshot task; on exit stop the task, source, then database."""
    db = Database(db_path())
    app.state.db = db
    task = None
    try:
        db.init()
        await app.state.source.start(sorted(wanted_tickers(db)))
        task = asyncio.create_task(
            snapshots.snapshot_loop(db, app.state.cache, snapshots.INTERVAL_SECONDS),
            name="snapshots",
        )
        app.state.snapshot_task = task
        yield
    finally:
        if task is not None:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task
        await app.state.source.stop()
        db.close()


def create_app() -> FastAPI:
    """Build the cache and source, register error handlers and mount the routers."""
    app = FastAPI(title="FinAlly", lifespan=lifespan)
    app.state.cache = PriceCache()
    app.state.source = create_market_data_source(app.state.cache)
    app.state.chat_lock = asyncio.Lock()
    register_handlers(app)
    app.include_router(health.router)
    app.include_router(portfolio.router)
    app.include_router(watchlist.router)
    app.include_router(chat.router)
    app.include_router(create_stream_router(app.state.cache, app.state.source))
    mount_frontend(app, static_dir())
    return app


app = create_app()
