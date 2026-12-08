"""Background portfolio snapshots for the P&L chart."""

import asyncio
import logging

from app.services.portfolio import record_snapshot

logger = logging.getLogger(__name__)

INTERVAL_SECONDS = 30


async def snapshot_loop(db, cache, interval):
    """Record a snapshot now and then every interval seconds until cancelled."""
    while True:
        try:
            await record_snapshot(db, cache)
        except Exception:
            logger.exception("snapshot failed")
        await asyncio.sleep(interval)
