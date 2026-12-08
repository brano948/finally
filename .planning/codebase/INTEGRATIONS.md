---
last_mapped_commit: 015b4f3d6409b16b23d6d51b7060e19de71a4767
last_mapped_at: 2026-11-18
---
# External Integrations

**Analysis Date:** 2026-11-18

## APIs & External Services

**LLM (chat assistant):**
- Anthropic-compatible endpoint - structured-output chat, trade and watchlist actions
  - SDK/Client: `anthropic` `AsyncAnthropic` in `backend/app/llm/client.py` (uses `messages.parse(..., output_format=LlmReply)` with `messages.create` fallbacks); schema in `backend/app/llm/schema.py`
  - Auth: `ANTHROPIC_AUTH_TOKEN`; endpoint `ANTHROPIC_BASE_URL`; model `ANTHROPIC_MODEL` (passed on every call, never hardcoded)
  - Missing vars: app still starts; only `/api/chat` reports the error
  - Mock: `LLM_MOCK=true` uses deterministic replies from `backend/app/llm/mock.py`

**Market data:**
- Massive (Polygon.io) REST API - optional real prices via batch snapshot polling
  - SDK/Client: `massive` `RESTClient`, run in a worker thread via `asyncio.to_thread` (`backend/app/market/massive_client.py`)
  - Auth: `MASSIVE_API_KEY`; selected in `backend/app/market/factory.py` (the only reader of the key)
  - Poll interval: `MASSIVE_POLL_INTERVAL` (default 15s for the free tier)
- Built-in GBM simulator (default when no key): `backend/app/market/`

## Data Storage

**Databases:**
- SQLite single file (`db/finally.db` locally, `/app/db/finally.db` in the container)
  - Connection: `DB_PATH` env var
  - Client: stdlib `sqlite3`, one shared connection with a write lock (`backend/app/db/database.py`); schema `backend/app/db/schema.sql`, created and seeded in the FastAPI lifespan

**File Storage:**
- Local filesystem only (static frontend served from `STATIC_DIR`)

**Caching:**
- In-process price cache (`backend/app/market/`); no external cache

## Authentication & Identity

**Auth Provider:**
- None. Single user hardcoded as `DEFAULT_USER = "default"` (`backend/app/config.py`)

## Monitoring & Observability

**Error Tracking:**
- None

**Logs:**
- Python `logging` module to stdout (container logs)

## CI/CD & Deployment

**Hosting:**
- Local Podman container (`Containerfile`, `scripts/`); no cloud target

**CI Pipeline:**
- GitHub Actions in `.github/workflows/`: `claude.yml` (`@claude` mentions) and `claude-code-review.yml` (PR review) using `anthropics/claude-code-action@v1`; secrets `ANTHROPIC_API_KEY`, `CLAUDE_CODE_OAUTH_TOKEN`
- No build or test workflow detected
- E2E: `test/e2e-containers.mjs` builds the image and starts two containers with plain `podman run` (mock LLM on 8001, no token on 8002); Playwright runs from the host

## Environment Configuration

**Required env vars:**
- `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_BASE_URL`, `ANTHROPIC_MODEL` (unless `LLM_MOCK=true`)

**Optional:** `MASSIVE_API_KEY`, `MASSIVE_POLL_INTERVAL`, `LLM_MOCK`, `DB_PATH`, `STATIC_DIR`

**Secrets location:**
- `.env` at repo root (gitignored, present; contents not read); passed to Podman with `--env-file`; template `.env.example`

## Webhooks & Callbacks

**Incoming:**
- None (SSE endpoint `GET /api/stream/prices` is a client-facing stream, not a webhook)

**Outgoing:**
- None

---

*Integration audit: 2026-11-18*
