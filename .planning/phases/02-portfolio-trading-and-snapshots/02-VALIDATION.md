---
phase: "2"
slug: "portfolio-trading-and-snapshots"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-11-18"
---

# Phase 2 — Validation Strategy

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
- **Before `/gsd-verify-work`:** Full suite and ruff green, plus a live `uv run uvicorn app.main:app --port 8000` smoke (buy via curl, `GET /api/portfolio`, `GET /api/portfolio/history`; Ctrl+C prints "Application shutdown complete" with no traceback)
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

Seeded from RESEARCH.md; the planner and executor refine task IDs and commands.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 2-XX-XX | TBD | TBD | TRADE-01/06 | — | Weighted-average avg_cost: buy 10 @100, buy 10 @120 gives qty 20, avg 110.0, cash 7800.0 | unit | `pytest tests/services/test_portfolio.py -k weighted` | ❌ W0 | ⬜ pending |
| 2-XX-XX | TBD | TBD | TRADE-06/07 | — | Partial sell keeps avg; full sell deletes row | unit | `pytest tests/services/test_portfolio.py -k sell` | ❌ W0 | ⬜ pending |
| 2-XX-XX | TBD | TBD | PORT-02 | — | After sell at 90: unrealized_pnl -300.0, pct_change -0.181818, total_value 9600.0 | unit | `pytest tests/services/test_portfolio.py -k loss` | ❌ W0 | ⬜ pending |
| 2-XX-XX | TBD | TBD | TRADE-04/05/08 | — | Oversell, no position, insufficient cash: error code; cash, positions and trades unchanged | unit | `pytest tests/services/test_portfolio.py -k reject` | ❌ W0 | ⬜ pending |
| 2-XX-XX | TBD | TBD | TRADE-02/03 | T-2 unicode ticker bypass; NaN quantity | ` aapl ` → AAPL; `AB1`, `TOOLONG`, `ß`, empty → invalid_ticker; 0, -1, NaN, inf, 0.00001 → invalid_quantity; 1.23456 → 1.2346 | unit | `pytest tests/services/test_tickers.py` | ❌ W0 | ⬜ pending |
| 2-XX-XX | TBD | TBD | TRADE-09/API-02 | T-2 upstream error echo | Off-watchlist ticker trades; `validate_ticker` False → 404; `BadResponse` and `MaxRetryError` → 502 with generic detail | api | `pytest tests/api/test_portfolio_api.py -k "unknown or market"` | ❌ W0 | ⬜ pending |
| 2-XX-XX | TBD | TBD | TRADE-10 | — | Route calls the same `execute_trade` the chat will import | unit | assert route module references `services.portfolio.execute_trade` | ❌ W0 | ⬜ pending |
| 2-XX-XX | TBD | TBD | API-01 | — | 400/404/405/422 bodies all carry `error` and `detail` | api | `pytest tests/api/test_errors.py` | ❌ W0 | ⬜ pending |
| 2-XX-XX | TBD | TBD | PORT-01 | — | Response shape and field names; empty portfolio cash 10000.0 | api | `pytest tests/api/test_portfolio_api.py -k portfolio` | ❌ W0 | ⬜ pending |
| 2-XX-XX | TBD | TBD | PORT-03/SNAP-02 | — | History oldest first, last 24 h only (25 h-old row excluded); +1 row after a trade (count delta) | api | `pytest tests/api/test_portfolio_api.py -k history` | ❌ W0 | ⬜ pending |
| 2-XX-XX | TBD | TBD | SNAP-01 | — | Loop with `interval=0.01` writes several rows; a failure inside the loop does not stop it | unit | `pytest tests/services/test_snapshots.py` | ❌ W0 | ⬜ pending |
| 2-XX-XX | TBD | TBD | FOUND-05 | — | After client exit: snapshot task cancelled, source stopped, DB closed; failed `source.start` still closes the DB | api | `pytest tests/api -k shutdown` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `backend/tests/services/test_portfolio.py`, `test_tickers.py`, `test_snapshots.py` — new (folder exists, empty)
- [ ] `backend/tests/api/test_portfolio_api.py`, `test_errors.py` — new
- [ ] `FrozenSource` fixture in `backend/tests/api/conftest.py` (or `tests/conftest.py`) — simulator rewrites prices every 500 ms, so tests need fixed prices
- [ ] Rewrite or delete `test_exactly_one_api_route` in `backend/tests/api/test_health.py` — it asserts `paths == ["/api/health"]` and fails once the portfolio router is included
- [ ] Test file basenames unique across `tests/api`, `tests/db`, `tests/services` (no `__init__.py`; pytest fails collection on duplicates)
- Framework install: none

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Live Massive path: 429 and network errors return 502, not 500 | API-02 | Needs a real key and rate limit | Set `MASSIVE_API_KEY`, trade an uncached ticker repeatedly, confirm 502 `market_unavailable` |

*Automated tests stub the Massive client; the live check is optional for this phase.*

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
