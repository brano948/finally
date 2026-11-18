---
last_mapped_commit: 0244411a3df483378df7fed41f443c7424d5da18
last_mapped_at: 2026-11-18
---
<!-- refreshed: 2026-11-18 -->
# Architecture

**Analysis Date:** 2026-11-18

## System Overview

Only the market data subsystem is implemented. The rest (portfolio, watchlist, chat, DB, frontend, Docker) is specified in `planning/PLAN.md` and not yet built. `backend/app/llm/`, `backend/app/routes/`, `backend/app/services/` and `backend/db/` contain only `__pycache__` (no tracked source). `frontend/` is empty.

```text
┌────────────────────────────────────────────────────────────┐
│ Consumers (SSE client today; portfolio/watchlist planned)  │
│  `backend/app/market/stream.py`  GET /api/stream/prices    │
└───────────────────────────┬────────────────────────────────┘
                            │ reads
                            ▼
┌────────────────────────────────────────────────────────────┐
│ PriceCache (versioned, lock-protected dict)                │
│  `backend/app/market/cache.py`                             │
└───────────────────────────▲────────────────────────────────┘
                            │ writes
        ┌───────────────────┴───────────────────┐
┌───────┴──────────────────┐        ┌───────────┴─────────────┐
│ SimulatorDataSource (GBM)│        │ MassiveDataSource (REST)│
│ `market/simulator.py`    │        │ `market/massive_client.py`│
└──────────────────────────┘        └─────────────────────────┘
        selected by `market/factory.py` (MASSIVE_API_KEY)
```

## Component Responsibilities

| Component | Responsibility | File |
|-----------|----------------|------|
| `MarketDataSource` | Abstract provider contract (start/stop/add/remove/validate) | `backend/app/market/interface.py` |
| `PriceCache` | Latest `PriceUpdate` per ticker, version counter, last-change time | `backend/app/market/cache.py` |
| `PriceUpdate` | Immutable price snapshot dataclass, `to_dict()` | `backend/app/market/models.py` |
| `GBMSimulator` / `SimulatorDataSource` | Correlated GBM stepping (Cholesky) + asyncio loop | `backend/app/market/simulator.py` |
| `MassiveDataSource` | Polls Massive batch snapshots in a worker thread | `backend/app/market/massive_client.py` |
| `create_market_data_source` | Only reader of `MASSIVE_API_KEY` | `backend/app/market/factory.py` |
| `create_stream_router` | SSE router factory | `backend/app/market/stream.py` |
| Seed prices/params | Realistic seed prices, drift, volatility | `backend/app/market/seed_prices.py` |

## Pattern Overview

**Overall:** Strategy pattern behind an abstract interface, with a shared cache as the single decoupling point (producer/consumer).

**Key Characteristics:**
- Consumers read the cache, never the source.
- Sources run as in-process asyncio background tasks (single process, one uvicorn worker required).
- Router factories hold no module-level state.
- Public API re-exported in `backend/app/market/__init__.py`.

## Layers

**Market data (`backend/app/market/`):**
- Purpose: produce, store and stream prices.
- Depends on: `fastapi`, `numpy`, `massive` SDK.
- Used by: planned services (portfolio, watchlist) and the FastAPI app (not yet created).

**Planned (not present):** `backend/app/routes/`, `backend/app/services/`, `backend/app/llm/`, `backend/db/` (schema/seed), per `planning/PLAN.md` section 4 and 11a.

## Data Flow

### Price streaming

1. `create_market_data_source(cache)` picks a source (`factory.py`).
2. `await source.start(tickers)` launches a task (`simulator-loop` ~500ms or `massive-poller`).
3. Source calls `cache.update(...)`, bumping `cache.version`.
4. `generate_events` in `stream.py` polls `cache.version` every 0.5s, yields one batched `data:` JSON event `{prices, market_closed}`; sends `: keepalive` after 15s idle; emits `retry: 1000`.

### Ticker validation

`validate_ticker` on a source guarantees that on True the ticker is tracked and cached (so tradeable immediately). Massive does a single-ticker snapshot call.

**State Management:** In-memory only (`PriceCache`); `threading.Lock` guards it.

## Key Abstractions

- `MarketDataSource` (`interface.py`): `is_live_market` property drives the "market closed" flag.
- `PriceUpdate` (`models.py`): price, previous_price, baseline, timestamp; derived change, direction, daily change %.

## Entry Points

- No FastAPI app/lifespan exists yet (planned: `backend/app/main.py` or similar).
- `backend/market_data_demo.py`: standalone demo script for the simulator.
- Tests: `backend/tests/`.

## Architectural Constraints

- **Threading:** single event loop; Massive sync client wrapped by `asyncio.to_thread`.
- **Global state:** none at module level other than loggers; cache instance is created by the caller.
- **Single worker:** price cache and tasks live in memory, so exactly one uvicorn worker.
- **Circular imports:** none detected.

## Anti-Patterns

### Reading prices from a source

**What happens:** Consumers could call a source for prices.
**Why it's wrong:** Breaks source-agnostic design.
**Do this instead:** Read `PriceCache` (`backend/app/market/cache.py`).

### Reading MASSIVE_API_KEY elsewhere

**Do this instead:** Only `backend/app/market/factory.py` reads it.

## Error Handling

**Strategy:** Log and continue in background loops (`_log_failure` in `massive_client.py`); invalid env values fall back to defaults with a warning (`factory.py`). API error contract (`{"error","detail"}`) is planned in `planning/PLAN.md`.

## Cross-Cutting Concerns

**Logging:** stdlib `logging.getLogger(__name__)` per module.
**Validation:** tickers normalised at the API boundary (planned); market layer assumes clean input.
**Authentication:** none (single user, `DEFAULT_USER` planned).

---

*Architecture analysis: 2026-11-18*
