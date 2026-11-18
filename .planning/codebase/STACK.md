---
last_mapped_commit: 015b4f3d6409b16b23d6d51b7060e19de71a4767
last_mapped_at: 2026-11-18
---
# Technology Stack

**Analysis Date:** 2026-11-18

## Languages

**Primary:**
- Python >=3.12 (Containerfile pins 3.12) - backend in `backend/app/`
- TypeScript 5 - frontend in `frontend/` (`frontend/tsconfig.json`) and E2E tests in `test/`

**Secondary:**
- SQL (SQLite) - schema in `backend/app/db/schema.sql`
- Bash / PowerShell - `scripts/start_mac.sh`, `scripts/stop_mac.sh`, `scripts/start_windows.ps1`, `scripts/stop_windows.ps1`

## Runtime

**Environment:**
- Python 3.12 slim (container), uvicorn with exactly one worker (in-memory price cache and background tasks)
- Node 22 slim (build stage only; frontend is a static export, no Node at runtime)

**Package Manager:**
- `uv` (backend) - lockfile `backend/uv.lock` present
- `npm` (frontend, `test/`) - lockfile `frontend/package-lock.json` present

## Frameworks

**Core:**
- FastAPI >=0.115 (locked 0.128.7) - REST, SSE, static file serving (`backend/app/main.py`)
- uvicorn[standard] >=0.32 - ASGI server
- Next.js 16.4.6 with React 19.3.0 - static export (`output: 'export'`) in `frontend/next.config.ts`
- Recharts ^3.11.0 - the only charting library (treemap, line charts, sparklines)
- Tailwind CSS 4.3.3 via `@tailwindcss/turbopack`

**Testing:**
- pytest >=8.3, pytest-asyncio (`asyncio_mode = "auto"`), pytest-cov, httpx - backend (`backend/pyproject.toml`)
- Vitest ^5.1.1 + @testing-library/react + jsdom - frontend (`frontend/vitest.config.ts`, `frontend/vitest.setup.ts`)
- Playwright ^1.65.1 - E2E (`test/playwright.config.ts`, `test/e2e/`)

**Build/Dev:**
- hatchling build backend (`backend/pyproject.toml`)
- ruff >=0.7 (line-length 100, rules E,F,I,N,W; E501 ignored)
- ESLint 9 + `eslint-config-next` (`frontend/eslint.config.mjs`)
- Podman multi-stage `Containerfile`

## Key Dependencies

**Critical:**
- `anthropic` >=2.10.0 (locked 2.10.0) - LLM chat via `AsyncAnthropic` (`backend/app/llm/client.py`)
- `massive` >=1.0.0 - Massive (Polygon.io) REST client for real market data (`backend/app/market/massive_client.py`)
- `numpy` >=2.0.0 - GBM simulator math
- `python-dotenv` >=1.2.1 - loads root `.env` for local runs (`backend/app/config.py`)
- `sqlite3` (stdlib) - single shared connection with write lock (`backend/app/db/database.py`)

## Configuration

**Environment:**
- `.env` at project root (gitignored; present), template `.env.example`
- Vars: `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_BASE_URL`, `ANTHROPIC_MODEL`, `MASSIVE_API_KEY`, `LLM_MOCK`
- Optional runtime vars: `MASSIVE_POLL_INTERVAL` (default 15s, min 2s, `backend/app/market/factory.py`), `DB_PATH` (default `<root>/db/finally.db`), `STATIC_DIR` (default `backend/static`) - see `backend/app/config.py`
- Container sets `STATIC_DIR=/app/static`, `DB_PATH=/app/db/finally.db`

**Build:**
- `Containerfile`, `.containerignore`
- `frontend/next.config.ts` (dev: rewrites `/api/*` to `http://localhost:8000`; prod: static export to `frontend/out`)
- `frontend/tsconfig.json`, `frontend/vitest.config.ts`
- `backend/pyproject.toml`

## Platform Requirements

**Development:**
- uv + Python 3.12+, Node 22, Podman (for container and `test/compose.test.yml`)
- Run backend locally with `uv run`; frontend with `npm run dev` (proxy to port 8000)

**Production:**
- Single Podman container, port 8000, named volume `finally-data` at `/app/db`
- Started via `scripts/start_mac.sh` / `scripts/start_windows.ps1` (`--env-file .env`)

---

*Stack analysis: 2026-11-18*
