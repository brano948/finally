---
last_mapped_commit: 0244411a3df483378df7fed41f443c7424d5da18
last_mapped_at: 2026-11-18
---
# External Integrations

**Analysis Date:** 2026-11-18

## APIs & External Services

**Market data (optional):**
- Massive (Polygon.io) REST API - real prices when key set
  - SDK/Client: `massive` (`RESTClient`, `SnapshotMarketType`, `TickerSnapshot`) in `backend/app/market/massive_client.py`
  - Auth: `MASSIVE_API_KEY`; poll interval `MASSIVE_POLL_INTERVAL`
  - Polls via asyncio task `massive-poller`; selected in `backend/app/market/factory.py`
  - Fallback: built-in GBM simulator `backend/app/market/simulator.py` when key is empty

**LLM (planned, not implemented):**
- Anthropic-compatible API via `anthropic` SDK
  - Auth: `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_BASE_URL`, `ANTHROPIC_MODEL`
  - `LLM_MOCK=true` for deterministic mock replies
  - `backend/app/llm/` is empty

## Data Storage

**Databases:**
- SQLite at `db/finally.db` (local) or `/app/db` volume (Docker); planned, `backend/db/` has no code yet

**File Storage:**
- Local filesystem only

**Caching:**
- In-memory price cache `backend/app/market/cache.py`

## Authentication & Identity

**Auth Provider:**
- None (single user, `user_id="default"`)

## Monitoring & Observability

**Error Tracking:**
- None

**Logs:**
- Python `logging` (module loggers, e.g. in `backend/app/market/factory.py`)

## CI/CD & Deployment

**Hosting:**
- Docker single container (planned)

**CI Pipeline:**
- None detected

## Environment Configuration

**Required env vars:**
- None required for startup; `MASSIVE_API_KEY` optional; `ANTHROPIC_*` needed for real chat

**Secrets location:**
- `.env` at project root (gitignored; present)

## Webhooks & Callbacks

**Incoming:**
- None. SSE endpoint `/api/stream/prices` streams from `backend/app/market/stream.py`

**Outgoing:**
- None

---

*Integration audit: 2026-11-18*
