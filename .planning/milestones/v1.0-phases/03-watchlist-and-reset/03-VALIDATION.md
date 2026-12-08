---
phase: "3"
slug: "watchlist-and-reset"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-11-19"
---

# Phase 3 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.2 + pytest-asyncio 1.3.0 (`asyncio_mode = "auto"`), Starlette `TestClient` |
| **Config file** | `backend/pyproject.toml` (`[tool.pytest.ini_options]`) |
| **Quick run command** | `cd backend && uv run --extra dev pytest tests/services tests/api tests/db -q` |
| **Full suite command** | `cd backend && uv run --extra dev pytest -q && uv run --extra dev ruff check app/ tests/` |
| **Estimated runtime** | ~10 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && uv run --extra dev pytest tests/services tests/api tests/db -q`
- **After every plan wave:** Run `cd backend && uv run --extra dev pytest -q && uv run --extra dev ruff check app/ tests/`
- **Before `/gsd-verify-work`:** Full suite and ruff green, plus a live `uv run uvicorn app.main:app --port 8000` smoke (add PYPL via curl, `GET /api/watchlist`, buy AAPL, `POST /api/portfolio/reset`, `GET /api/watchlist` shows the ten defaults; Ctrl+C prints "Application shutdown complete" with no traceback)
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

Seeded from RESEARCH.md; the planner refined task IDs and commands.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 3-01-01 | 01 | 1 | WATCH-01/02/07 | T-03-01 | Tracer: POST /api/watchlist adds PYPL (200, body `ticker`); GET lists it with a price; route and service share one function | api | `cd backend && uv run --extra dev pytest tests/api/test_watchlist_api.py -k post_adds_ticker -q` | ❌ W0 | ⬜ pending |
| 3-01-02 | 01 | 1 | WATCH-02/03/04/05/06 | T-03-01, T-03-02, T-03-04, T-03-05 | Parameterised SQL; normalised input; duplicate and not-in-list rejected, and a repeat add of a watchlist ticker with no cached price returns 400 `duplicate_watchlist` without calling the provider; held ticker keeps position and price; unheld ticker leaves cache; failed add leaves no tracked residue | unit | `cd backend && uv run --extra dev pytest tests/services/test_watchlist.py -q` | ❌ W0 | ⬜ pending |
| 3-01-03 | 01 | 1 | WATCH-01/02/03/04/05/07 | T-03-03, T-03-05 | HTTP statuses and bodies per contract; 502 `market_unavailable` with no upstream text; DELETE returns 200 and 400 bodies; held ticker keeps price over HTTP | api | `cd backend && uv run --extra dev pytest tests/api/test_watchlist_api.py -q` | ❌ W0 | ⬜ pending |
| 3-02-01 | 02 | 2 | RESET-01/02 | T-03-08 | Tracer: reset clears a trade and a held non-default ticker, restores the ten defaults, returns 200 `cash_balance` 10000.0 | api | `cd backend && uv run --extra dev pytest tests/api/test_reset_api.py -k end_to_end -q` | ❌ W0 | ⬜ pending |
| 3-02-02 | 02 | 2 | RESET-01/02, CHAT-08 | T-03-08, T-03-09, T-03-12 | Positions, trades, snapshots, chat and cash cleared; watchlist and tracking restored; failed seed rolls back every table and tracking still matches the database | unit | `cd backend && uv run --extra dev pytest tests/services/test_reset.py -q` | ❌ W0 | ⬜ pending |
| 3-02-03 | 02 | 2 | RESET-01/02, CHAT-08 | T-03-07, T-03-10, T-03-11 | Full criterion 4 over HTTP; no snapshot recorded; idempotent second reset; GET on reset path returns 405 error envelope; route and service share one function | api | `cd backend && uv run --extra dev pytest tests/api/test_reset_api.py -q` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `backend/tests/services/test_watchlist.py`, `backend/tests/services/test_reset.py` — new
- [ ] `backend/tests/api/test_watchlist_api.py`, `backend/tests/api/test_reset_api.py` — new
- [ ] Test file basenames unique across `tests/api`, `tests/db`, `tests/services` (the four new names do not collide with Phase 2 names)
- [ ] `backend/tests/api/test_health.py` is NOT edited in this phase; route registration is checked by presence assertions inside the two API test files (research Pitfall 8)
- Framework install: none

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Live uvicorn process: add, trade, reset over curl; Ctrl+C shuts down cleanly | RESET-01, WATCH-02 | The in-process TestClient does not exercise the real server process or its shutdown log | Plan 03-02 Task 3 `<human-check>`: run `DB_PATH` under a temporary directory with `uv run uvicorn app.main:app --port 8000`, POST PYPL, buy AAPL, POST reset, GET portfolio and watchlist, then Ctrl+C |
| Live Massive add shows null price before the first poll | WATCH-02 | Needs a real `MASSIVE_API_KEY` and market hours; automated tests stub the source | Optional. Set `MASSIVE_API_KEY`, POST an uncached ticker, confirm 200 and `price` null in `GET /api/watchlist` until the next poll |

*Automated tests stub the market source; the live checks are optional for the watchlist path and required only for the reset smoke above.*

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending

## Validation Audit 2026-11-19

| Metric | Count |
|---|---|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |
