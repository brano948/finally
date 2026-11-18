---
last_mapped_commit: 0244411a3df483378df7fed41f443c7424d5da18
last_mapped_at: 2026-11-18
---
# Technology Stack

**Analysis Date:** 2026-11-18

## Languages

**Primary:**
- Python >=3.12 (3.12 pinned for Docker) - backend in `backend/app/`

**Secondary:**
- TypeScript (Next.js) - planned in `frontend/` (directory is currently empty)

## Runtime

**Environment:**
- Python 3.12, uvicorn (single worker, in-memory price cache)
- Node 22 (planned, for frontend build only)

**Package Manager:**
- uv (Python); lockfile present: `backend/uv.lock`
- npm for frontend (planned); `test/` has a `node_modules` with Playwright but no `package.json`

## Frameworks

**Core:**
- FastAPI >=0.115 - HTTP API and SSE (`backend/pyproject.toml`)
- uvicorn[standard] >=0.32 - ASGI server
- numpy >=2.0 - GBM simulation in `backend/app/market/simulator.py`

**Testing:**
- pytest >=8.3, pytest-asyncio >=0.24 (`asyncio_mode = "auto"`), pytest-cov >=5.0
- Playwright (`@playwright/test`) installed in `test/node_modules` for planned E2E

**Build/Dev:**
- hatchling build backend (wheel packages = `app`)
- ruff >=0.7 (line-length 100, rules E,F,I,N,W; E501 ignored)
- rich >=13 (dev, used by `backend/market_data_demo.py`)

## Key Dependencies

**Critical:**
- `massive` >=1.0 - Massive (Polygon.io) REST client, `backend/app/market/massive_client.py`
- `numpy` - price generation

**Planned (not yet in pyproject):** `anthropic` SDK for chat; Next.js, Tailwind, Recharts for the frontend. Backend dirs `backend/app/llm`, `routes`, `services`, `backend/db` contain no source yet.

## Configuration

**Environment:**
- `.env` present (not read); `.env.example` committed
- `MASSIVE_API_KEY` selects Massive vs simulator; `MASSIVE_POLL_INTERVAL` overrides poll seconds (`backend/app/market/factory.py`)
- Planned: `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_BASE_URL`, `ANTHROPIC_MODEL`, `LLM_MOCK`

**Build:**
- `backend/pyproject.toml` (also holds pytest, ruff, coverage config)

## Platform Requirements

**Development:**
- uv, Python 3.12; run with `uv run`

**Production:**
- Single Docker container on port 8000, SQLite volume `finally-data` at `/app/db` (Dockerfile not yet written)

---

*Stack analysis: 2026-11-18*
