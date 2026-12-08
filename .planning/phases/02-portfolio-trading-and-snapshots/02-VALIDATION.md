---
phase: "2"
slug: "portfolio-trading-and-snapshots"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: validated
nyquist_compliant: true
wave_0_complete: true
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

Audited after plans 02-01 to 02-05 (gap closures 02-04, 02-05 included). Every row ran green.

| Plan | Requirement | Automated Command (from `backend/`, `uv run --extra dev pytest -q`) | File Exists | Status |
|------|-------------|------|-------------|--------|
| 2-01 | TRADE-01/06 | `tests/services/test_portfolio.py -k weighted` | yes | green |
| 2-01 | TRADE-06/07 | `tests/services/test_portfolio.py -k sell` | yes | green |
| 2-02 | PORT-02 | `tests/services/test_portfolio.py -k loss` | yes | green |
| 2-01 | TRADE-04/05/08 | `tests/services/test_portfolio.py -k reject` | yes | green |
| 2-01 | TRADE-02/03 | `tests/services/test_tickers.py` | yes | green |
| 2-01 | TRADE-09/API-02 | `tests/api/test_portfolio_api.py -k "unknown or market"` | yes | green |
| 2-01 | TRADE-10 | `tests/api/test_portfolio_api.py::test_route_calls_shared_execute_trade` | yes | green |
| 2-01 | API-01 | `tests/api/test_errors.py tests/api/test_unexpected_error.py` | yes | green |
| 2-02 | PORT-01 | `tests/api/test_portfolio_api.py -k portfolio tests/api/test_portfolio_read_api.py` | yes | green |
| 2-02 | PORT-03/SNAP-02 | `tests/api/test_portfolio_history_api.py tests/services/test_history.py` | yes | green |
| 2-03 | SNAP-01 | `tests/services/test_snapshots.py tests/api/test_snapshot_startup.py` | yes | green |
| 2-03 | FOUND-05 | `tests/api/test_shutdown.py` | yes | green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `backend/tests/services/test_portfolio.py`, `test_tickers.py`, `test_snapshots.py` — new (folder exists, empty)
- [x] `backend/tests/api/test_portfolio_api.py`, `test_errors.py` — new
- [x] `FrozenSource` fixture in `backend/tests/api/conftest.py` (or `tests/conftest.py`) — simulator rewrites prices every 500 ms, so tests need fixed prices
- [x] Rewrite or delete `test_exactly_one_api_route` in `backend/tests/api/test_health.py` — it asserts `paths == ["/api/health"]` and fails once the portfolio router is included
- [x] Test file basenames unique across `tests/api`, `tests/db`, `tests/services` (no `__init__.py`; pytest fails collection on duplicates)
- Framework install: none

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Live Massive path: 429 and network errors return 502, not 500 | API-02 | Needs a real key and rate limit | Set `MASSIVE_API_KEY`, trade an uncached ticker repeatedly, confirm 502 `market_unavailable` |

*Automated tests stub the Massive client; the live check is optional for this phase.*

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 15s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** validated 2026-11-19 (296 passed, ruff clean)

## Validation Audit 2026-11-19

| Metric | Count |
|---|---|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |
