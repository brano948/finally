# FinAlly — AI Trading Workstation

## What This Is

FinAlly (Finance Ally) is an AI-powered trading workstation. It streams live market data, lets a single user trade a simulated $10,000 portfolio, and includes an LLM chat assistant that analyzes positions and executes trades and watchlist changes on the user's behalf. It looks and feels like a modern Bloomberg terminal with an AI copilot, runs in one Podman container on port 8000, and is the capstone project for an agentic AI coding course.

## Core Value

A user opens `http://localhost:8000` and immediately sees live-streaming prices, a $10k portfolio they can trade instantly, and an AI assistant that can execute trades through natural language. All of it runs from one container with no login.

## Requirements

### Validated

- ✓ Market data layer: `MarketDataSource` interface, GBM simulator (correlated moves, random events, ~500ms ticks), Massive REST poller, shared `PriceCache`, SSE stream helpers. Existing, committed and tested (`backend/app/market/`, `planning/MARKET_DATA_SUMMARY.md`)
- ✓ Backend skeleton: FastAPI app, lifespan that creates and seeds SQLite, `GET /api/health`, uv project, pytest — Phase 1
- ✓ SQLite schema (six tables, `user_id` default on all) with a single write lock and a separate WAL read connection — Phase 1
- ✓ SSE stream `GET /api/stream/prices` mounted on the price cache, covering the watchlist and open positions, with `market_closed` — Phase 4

### Active

Rebuilt from scratch per `planning/PLAN.md`. That document is the authoritative spec.

- [ ] One transaction per trade (the write lock and schema are in place; the trade service is Phase 2)
- [ ] Portfolio service and endpoints: trade (market orders, weighted avg cost, no shorting, 4-decimal quantity), portfolio summary, 24h history, reset
- [ ] Watchlist endpoints: list with prices, add, remove (positions keep streaming after removal)
- [ ] 30-second portfolio snapshot background task, plus a snapshot after each trade
- [ ] Error contract `{error, detail}` with the specified codes and status mapping
- [ ] Chat: `POST /api/chat` and `GET /api/chat` history, structured output (native, then forced tool, then JSON text with one retry), auto-executed actions, a deterministic `LLM_MOCK` mode, and a clear error when the token is missing
- [ ] Frontend (Next.js static export, TypeScript, Tailwind dark theme, Recharts): header (live total, cash, connection dot), watchlist with flash and sparklines, main chart, heatmap, P&L chart, positions table, trade bar, collapsible AI chat panel, reset
- [ ] FastAPI serves the static export with an `index.html` fallback
- [ ] Multi-stage Containerfile (Node 22 to Python 3.12, one uvicorn worker), named volume, start/stop scripts for Mac/Linux and Windows
- [ ] Tests: backend unit tests (portfolio, LLM parsing, routes), minimal frontend tests, and Playwright E2E against containers started by `test/e2e-containers.mjs` (mock LLM)

### Out of Scope

- Authentication and multi-user support — single user by design (schema keeps `user_id` for the future)
- Limit orders, order book, fees, partial fills — market orders only, to keep portfolio math simple
- WebSockets — SSE one-way push is enough
- Token-by-token LLM streaming — the full JSON reply plus a loading indicator is enough
- Postgres or other DB servers — SQLite, self-contained
- Root compose file for production — single `podman run`

## Context

- Brownfield repo, rebuilt by choice: the user chose to rebuild everything except the committed market data layer from scratch per PLAN.md. An uncommitted prior implementation exists in the working tree (backend routes/services/db/llm, frontend, Containerfile, scripts, E2E). Phases may consult it but should not assume it is correct. Codebase map: `.planning/codebase/`.
- Known concerns from the map: the real LLM gateway path has never run (the token was expired, 401), Podman port forwarding on Windows/WSL to localhost is unreliable, and a stray `NUL` file at the repo root can break git tooling.
- Development on Windows 11 (Git Bash / PowerShell); scripts must also work on macOS/Linux.

## Constraints

- **Tech stack**: FastAPI + uv (Python 3.12), Next.js static export + TypeScript + Tailwind + Recharts, SQLite, Anthropic Python SDK, Podman. Fixed by PLAN.md
- **LLM config**: only from `.env` (`ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_BASE_URL`, `ANTHROPIC_MODEL`); never hardcoded
- **Runtime**: single process, single uvicorn worker, because the price cache and background tasks live in memory
- **Deployment**: one container, one port (8000), same-origin `/api`, no CORS
- **Code style**: simple, incremental, no overengineering, `uv run` / `uv add` only, no emojis in code, latest library APIs
- **Visual**: dark theme (`#0d1117`/`#1a1a2e`), accent `#ecad0a`, blue `#209dd7`, purple `#753991` submit buttons

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Rebuild everything except market data from scratch | User choice; PLAN.md is the spec | — Pending |
| SSE over WebSockets | One-way push only | — Pending |
| Static Next.js export served by FastAPI | Single origin, single port | — Pending |
| LLM auto-executes trades without confirmation | Fake money; demonstrates agentic AI | — Pending |
| Structured-output fallback chain | Gateway support unverified | — Pending |
| `user_id` on all six tables, including `users_profile` | Future multi-user without migration (Phase 1 D1; PLAN.md section 7 lags) | ✓ Good |
| One write connection plus a separate WAL reader | Reads never see uncommitted writes (review WR-02) | ✓ Good |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-11-20 after Phase 4*
