---
last_mapped_commit: 015b4f3d6409b16b23d6d51b7060e19de71a4767
last_mapped_at: 2026-11-18
---
<!-- refreshed: 2026-11-18 -->
# Architecture

**Analysis Date:** 2026-11-18

## System Overview

```text
┌─────────────────────────────────────────────────────────────┐
│ Browser: Next.js static export  `frontend/app/page.tsx`      │
│  components/*  ·  lib/api.ts (REST)  ·  lib/usePrices.ts (SSE)│
└──────────────┬───────────────────────────┬──────────────────┘
        /api/* REST                 /api/stream/prices (SSE)
               ▼                           ▼
┌─────────────────────────────────────────────────────────────┐
│ FastAPI app  `backend/app/main.py`                           │
│  routes/*  (thin)   market/stream.py (SSE router)            │
└──────────────┬───────────────────────────┬──────────────────┘
               ▼                           ▼
┌──────────────────────────────┐  ┌──────────────────────────┐
│ services/*  (business logic) │  │ market/  PriceCache      │
│ portfolio, watchlist, chat,  │◄─┤ MarketDataSource (ABC):  │
│ tracking, pricing, snapshots │  │ simulator | massive      │
└──────────────┬───────────────┘  └──────────────────────────┘
               ▼
┌──────────────────────────────┐   ┌─────────────────────────┐
│ db/database.py  SQLite       │   │ llm/client.py Anthropic │
│ db/schema.sql                │   │ llm/mock.py             │
└──────────────────────────────┘   └─────────────────────────┘
```

## Component Responsibilities

| Component | Responsibility | File |
|-----------|----------------|------|
| App factory/lifespan | Wires db, cache, source, routers, SPA fallback | `backend/app/main.py` |
| Config | Env-driven paths, constants (`DEFAULT_USER`, tickers, cash) | `backend/app/config.py` |
| Errors | `AppError` + contract handler (`{error, detail}`) | `backend/app/errors.py` |
| Database | Shared SQLite connection, single write lock, transactions | `backend/app/db/database.py` |
| Portfolio service | Valuation, trade exec, history, reset | `backend/app/services/portfolio.py` |
| Watchlist service | Add/remove/list tickers | `backend/app/services/watchlist.py` |
| Chat service | Context, LLM call, auto-execute actions, persist | `backend/app/services/chat.py` |
| Tracking | Syncs source tickers to watchlist ∪ positions | `backend/app/services/tracking.py` |
| Pricing | `ensure_price` validates unseen tickers | `backend/app/services/pricing.py` |
| Snapshots | 30s background portfolio snapshot loop | `backend/app/services/snapshots.py` |
| Market data | Cache, simulator, Massive client, SSE | `backend/app/market/` |
| LLM | Structured-output client with fallbacks, mock | `backend/app/llm/` |
| Frontend page | Owns state, composes panels | `frontend/app/page.tsx` |

## Pattern Overview

**Overall:** Single-process layered monolith (routes -> services -> db/market) with a static SPA served by the same FastAPI app.

**Key Characteristics:**
- Routes are thin; all logic lives in `services/` and is shared by REST and LLM paths (e.g. `portfolio.execute_trade`).
- Shared state hangs on `app.state` (`db`, `cache`, `source`) and is passed explicitly into service functions.
- Market data is behind the `MarketDataSource` ABC (`backend/app/market/interface.py`); consumers read only `PriceCache`.
- Single-user: every query filters `user_id = DEFAULT_USER`.

## Layers

**Routes:** `backend/app/routes/` - request models, delegate to services via `request.app.state`.
**Services:** `backend/app/services/` - business rules, raise `AppError`. Depends on db, market.
**Persistence:** `backend/app/db/` - `Database.query/query_one` (reads), `async with db.write()` (locked transaction).
**Market:** `backend/app/market/` - `factory.py` picks simulator or Massive by `MASSIVE_API_KEY`.
**Frontend:** `frontend/components/` (presentational), `frontend/lib/` (api, SSE hook, types, format).

## Data Flow

### Trade (REST)

1. `POST /api/portfolio/trade` (`backend/app/routes/portfolio.py`)
2. `execute_trade` normalizes ticker/qty, `ensure_price` from cache or source validation (`backend/app/services/portfolio.py`)
3. `db.write()` transaction: cash update, position upsert, trade insert; then `sync_tracked`, `record_snapshot`
4. Frontend `refresh()` refetches watchlist/portfolio/history (`frontend/app/page.tsx`)

### Chat

1. `POST /api/chat` -> `services/chat.chat` builds context + last 20 messages (or `mock_reply` if `LLM_MOCK=true`)
2. `llm/client.ask` tries native structured output, forced tool, then JSON-text with retry
3. `run_actions` executes trades/watchlist changes through the same services, each marked executed/failed
4. `store` persists both messages; response `{message, actions}`; UI calls `onActions=refresh`

### Price streaming

1. Source background task writes to `PriceCache`
2. `market/stream.py` emits one batched SSE event (~500ms) incl. `market_closed`
3. `usePrices` (`EventSource`) updates prices and 120-point sparkline history

**State Management:** Backend: SQLite plus in-memory cache. Frontend: React `useState` in `page.tsx`, live values recomputed from SSE prices.

## Key Abstractions

- `MarketDataSource` - `backend/app/market/interface.py`; impls `simulator.py`, `massive_client.py`.
- `PriceCache` - `backend/app/market/cache.py`.
- `Database` - `backend/app/db/database.py`.
- `AppError` - `backend/app/errors.py`.
- `LlmReply` pydantic schema - `backend/app/llm/schema.py`.

## Entry Points

- `backend/app/main.py:app` - uvicorn target (`app.main:app`); lifespan inits DB, starts source and snapshot task.
- `frontend/app/page.tsx` - single page.
- `Containerfile`, `scripts/start_*`, `test/e2e-containers.mjs` - deployment/E2E.

## Architectural Constraints

- **Threading:** Single asyncio loop, one uvicorn worker (cache and tasks are in memory).
- **Global state:** `app.state.{db,cache,source}`; `app = create_app()` module-level in `main.py`; `.env` loaded at import in `config.py`.
- **SQLite:** one connection with `check_same_thread=False`; reads unlocked, writes serialized by `asyncio.Lock`.
- **Frontend:** static export in prod (`output: "export"`); dev proxies `/api` to `localhost:8000` (`frontend/next.config.ts`).

## Anti-Patterns

### Business logic in routes
**What happens:** Not present; keep it that way.
**Do this instead:** Add logic in `backend/app/services/` and call it from the route and chat flow.

### Writes outside `db.write()`
**Why it's wrong:** Breaks atomic trades and the single write lock.
**Do this instead:** Use `async with db.write() as conn:` as in `services/portfolio.py`.

## Error Handling

**Strategy:** Raise `AppError(code, detail)`; `STATUS` map in `backend/app/errors.py` sets HTTP status. Request validation errors return 400 `invalid_request`. Chat actions catch `AppError` per item (`services/chat.attempt`).

## Cross-Cutting Concerns

**Logging:** stdlib `logging` (`basicConfig` INFO in `main.py`).
**Validation:** `services/tickers.py` normalizers; pydantic request models.
**Authentication:** None (single user).

---

*Architecture analysis: 2026-11-18*
