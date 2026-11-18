"""FastAPI app: lifespan wiring and the health route."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import db_path
from app.db import Database
from app.market import PriceCache, create_market_data_source
from app.routes import health
from app.services.tracking import wanted_tickers

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create the cache and market source, open the database; always release both."""
    app.state.cache = PriceCache()
    app.state.source = create_market_data_source(app.state.cache)
    db = Database(db_path())
    db.init()
    app.state.db = db
    try:
        await app.state.source.start(sorted(wanted_tickers(db)))
        yield
    finally:
        await app.state.source.stop()
        db.close()


def create_app() -> FastAPI:
    """Build the application and mount the health router."""
    app = FastAPI(title="FinAlly", lifespan=lifespan)
    app.include_router(health.router)
    return app


app = create_app()
