# FinAlly Agent Team Plan

Shared contract for the build team. `PLAN.md` is the product spec; this file says who owns what and how we work together.

## Team and File Ownership

Only edit files you own. To change someone else's file, message its owner.

| Agent (name) | Owns | Notes |
|---|---|---|
| `frontend` | `frontend/` | Next.js (TypeScript), static export, Tailwind, Recharts, React Testing Library. |
| `backend-api` | `backend/app/main.py`, `backend/app/routes/`, `backend/app/services/` | FastAPI app, lifespan, REST routes, SSE wiring, portfolio/watchlist services. |
| `database` | `backend/db/` | `schema.sql`, startup init, seed data, data-access functions, single write lock, transactions. |
| `llm` | `backend/app/llm/` | Anthropic SDK client, prompt, structured output, mock mode, chat orchestration. |
| `integration-tester` | `test/` | Playwright E2E tests, `docker-compose.test.yml`. Reports bugs to owners; does not fix app code. |
| `devops` | `Dockerfile`, `.dockerignore`, `scripts/`, `README.md`, `.env.example` | Docker build/run, start/stop scripts. |

Frozen (do not change without the lead): `backend/app/market/` (market data is complete, see `MARKET_DATA_SUMMARY.md`), `planning/PLAN.md`, `.claude/settings.json`.

Every agent owns the unit tests for its area: `backend/tests/<area>/` for backend agents, `frontend/` tests for `frontend`.

## Contracts

- **REST and SSE**: exactly as `PLAN.md` section 8 (paths, error body `{"error", "detail"}`, error codes).
- **Database**: exactly as `PLAN.md` section 7 (tables, `user_id` default `"default"`, `DEFAULT_USER` constant, seed data).
- **Market data**: use `from app.market import PriceCache, create_market_data_source, create_stream_router`. Do not reimplement it. Tracked set = watchlist union positions. Call `remove_ticker` only when a ticker is on neither list.
- **Trades**: market orders only, fill at `cache.get_price()`. Manual API and LLM trades call the same service function (`backend/app/services/portfolio.py`).
- **Watchlist**: manual API and LLM changes call the same service function (`backend/app/services/watchlist.py`).
- **LLM**: `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_BASE_URL`, `ANTHROPIC_MODEL` from the environment; the model is passed on each call. Structured output first, then forced tool call, then JSON-in-text with one retry (`PLAN.md` section 9). Mock mode per `PLAN.md` section 9 when `LLM_MOCK=true`.
- **Secrets**: never print or commit `.env` contents or tokens. Read `.env.example` for variable names.

## Work Rules

- Follow `CLAUDE.md` (user global) and `planning/PLAN.md` (project). Small, incremental steps. Validate each increment before the next.
- Python: `uv run ...` and `uv add ...` only. Tests: `uv run --extra dev pytest`. Lint: `uv run --extra dev ruff check app/ tests/`.
- Use latest library APIs. Check current docs before relying on a version-specific API.
- No emojis in code, prints, or logs. Concise docstrings, few other comments.
- Do not commit. The lead decides when to commit.
- Report to the lead (`main`) when an increment is done, with the validation command and its result.
- Cross-area issues: message the owning agent directly by name, and copy `main` only if it blocks you.

## Increments

Built in the order from `PLAN.md` section 11a. Parallel work is allowed only where dependencies are already satisfied.

1. **Foundation** (parallel): `database` schema, init and seed; `backend-api` skeleton (`main.py`, lifespan, `GET /api/health`); `frontend` static shell with mock data; `devops` Dockerfile and scripts skeleton; `llm` mock-mode chat module against a plain interface; `integration-tester` Playwright harness.
2. **Portfolio**: `backend-api` trade service and `GET /api/portfolio`, `GET /api/portfolio/history`, `POST /api/portfolio/trade`. Test logic first. Depends on `database`.
3. **Watchlist and reset**: `GET/POST/DELETE /api/watchlist`, `POST /api/portfolio/reset`.
4. **SSE**: mount `create_stream_router` with the shared cache; `frontend` connects `EventSource` to real data.
5. **Frontend panels**, one at a time: header and watchlist with sparklines, main chart, heatmap, P&L chart, positions table, trade bar.
6. **Chat**: `llm` mock mode, then the real path. `backend-api` exposes `POST /api/chat` and `GET /api/chat`. `frontend` chat panel.
7. **Packaging and E2E**: `devops` Docker image and scripts; `integration-tester` full Playwright suite against `docker-compose.test.yml` with `LLM_MOCK=true`.

## Defect Loop

`integration-tester` reports each failure to the owning agent with: scenario, steps, expected vs actual, and the first failing assertion or log line. The owner reproduces it, identifies the root cause with evidence, fixes it, and confirms with a test. The owner then tells the tester to re-run.
