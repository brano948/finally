# FinAlly — AI Trading Workstation

## What This Is

FinAlly (Finance Ally) is an AI-powered trading workstation. It streams live market data, lets a single user trade a simulated $10,000 portfolio, and includes an LLM chat assistant that analyzes positions and executes trades and watchlist changes on the user's behalf. It looks and feels like a modern Bloomberg terminal with an AI copilot, runs in one Podman container on port 8000, and is the capstone project for an agentic AI coding course.

## Core Value

A user opens `http://localhost:8000` and immediately sees live-streaming prices, a $10k portfolio they can trade instantly, and an AI assistant that can execute trades through natural language. All of it runs from one container with no login.

## Current State

v1.0 MVP shipped 2026-12-08 (7 phases, 33 plans). The full spec in `planning/PLAN.md` is built: backend, terminal frontend, AI chat, container, start/stop scripts and the Playwright E2E suite. Verified on a fresh Windows machine: 447 backend tests, 96 frontend tests and 10 E2E tests (30 of 30 over three repeats) pass; the app runs from `scripts/start_windows.ps1`.

Closed as an override: phases 5, 6 and 7 still carry `human_needed` verification (browser layout checks, such as chat docking and collapse, were never run as formal UAT). The owner opened the running app and accepted it. See `milestones/v1.0-phases/*/…-VERIFICATION.md`.

## Requirements

### Validated

- ✓ Market data layer: `MarketDataSource` interface, GBM simulator, Massive REST poller, shared `PriceCache`, SSE stream helpers — pre-v1.0
- ✓ Backend skeleton, SQLite schema (six tables, `user_id` default), single write lock plus WAL reader, `GET /api/health` — v1.0
- ✓ Portfolio service and endpoints: trade (market orders, weighted avg cost, no shorting, 4-decimal quantity), portfolio summary, 24h history, 30-second and post-trade snapshots, error contract — v1.0
- ✓ Watchlist endpoints and portfolio reset — v1.0
- ✓ SSE stream `GET /api/stream/prices` with `market_closed` — v1.0
- ✓ Frontend (Next.js static export, Tailwind dark theme, Recharts): header, watchlist with flash and sparklines, main chart, heatmap, P&L chart, positions table, trade bar, reset; served by FastAPI with `index.html` fallback — v1.0
- ✓ Chat: `POST/GET /api/chat`, structured-output fallback chain (native verified on the real gateway), auto-executed actions, `LLM_MOCK` mode, clear missing-token error, collapsible chat panel — v1.0
- ✓ Multi-stage Containerfile (Node 22, Python 3.12, one worker), named volume, start/stop scripts for Mac/Linux and Windows — v1.0
- ✓ Tests: backend unit tests, minimal frontend tests, Playwright E2E against containers started by `test/e2e-containers.mjs` — v1.0

### Active

Next milestone not defined yet. Known candidates:

- [ ] 40px collapsed rail for the chat panel (06-UI-REVIEW fix 1; collapse currently only hides the body)
- [ ] Re-run formal verification for phases 5 to 7 if a verified closeout is wanted
- [ ] Flaky `test_latest_snapshot_matches_valuation` on Windows (coarse clock ties in `recorded_at`; needs a tie-breaker)

### Out of Scope

- Authentication and multi-user support — single user by design (schema keeps `user_id` for the future)
- Limit orders, order book, fees, partial fills — market orders only, to keep portfolio math simple
- WebSockets — SSE one-way push is enough
- Token-by-token LLM streaming — the full JSON reply plus a loading indicator is enough
- Postgres or other DB servers — SQLite, self-contained
- Root compose file for production — single `podman run`; E2E uses plain `podman run` too

## Context

- Rebuilt from scratch on top of the committed market data layer, per `planning/PLAN.md`. The earlier uncommitted implementation is kept under `prior-impl/` for reference only. Codebase map: `.planning/codebase/`.
- Podman on Windows uses a WSL2 machine (`podman machine start` after a reboot); memory cannot be changed with `podman machine set` on WSL.
- A stray `_NUL` file at the repo root can confuse git tooling and is untracked.
- Development on Windows 11 (Git Bash / PowerShell); scripts also work on macOS/Linux. The host runs Node 26 (frontend tests, lint and build pass); the container image pins Node 22.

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
| Rebuild everything except market data from scratch | User choice; PLAN.md is the spec | ✓ Good — shipped v1.0 |
| SSE over WebSockets | One-way push only | ✓ Good — E2E reconnect test passes |
| Static Next.js export served by FastAPI | Single origin, single port | ✓ Good |
| LLM auto-executes trades without confirmation | Fake money; demonstrates agentic AI | ✓ Good |
| Structured-output fallback chain | Gateway support unverified | ✓ Good — native path won on the real gateway |
| `user_id` on all six tables, including `users_profile` | Future multi-user without migration | ✓ Good |
| One write connection plus a separate WAL reader | Reads never see uncommitted writes (review WR-02) | ✓ Good |
| E2E containers through plain `podman run` (`test/e2e-containers.mjs`), no compose file | Needs two containers (mock and no-token); avoids a compose tool dependency | ✓ Good — `compose.test.yml` deleted 2026-12-08 |
| Close v1.0 with phases 5-7 at `human_needed` | Owner accepted the running app; no formal browser UAT | ⚠️ Revisit if a verified closeout is needed |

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
*Last updated: 2026-12-08 after v1.0 milestone*
