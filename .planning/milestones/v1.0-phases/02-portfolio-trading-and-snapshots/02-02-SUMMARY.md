---
phase: 02-portfolio-trading-and-snapshots
plan: 02
subsystem: api
tags: [fastapi, sqlite, portfolio, valuation, history, pytest]

requires:
  - phase: 02-portfolio-trading-and-snapshots
    provides: get_portfolio, total_unrounded and record_snapshot from plan 02-01
provides:
  - GET /api/portfolio returning cash_balance, total_value, unrealized_pnl and positions
  - GET /api/portfolio/history returning a bare list of total_value and recorded_at, last 24 hours, oldest first
  - get_history service function
  - Hand-calculated valuation, history window and HTTP loss scenario tests
affects: [02-03 snapshot loop, 05 frontend positions table and P&L chart, 06 chat]

actuals:
  tokens: 6000
  tasks: 3
  commits: 3
plan_head_before: 7037d866b25a8c86c651e62595da7dab044a6b40
plan_head_after: 994162958006919019bca98dda3c03e976429e8b

tech-stack:
  added: []
  patterns:
    - "Read routes call synchronous service functions that read through db.query on the reader connection"
    - "History window is a UTC isoformat string comparison in SQL, valid because every recorded_at comes from now()"

key-files:
  created:
    - backend/tests/services/test_valuation.py
    - backend/tests/services/test_history.py
    - backend/tests/api/test_portfolio_read_api.py
    - backend/tests/api/test_portfolio_history_api.py
  modified:
    - backend/app/services/portfolio.py
    - backend/app/routes/portfolio.py

key-decisions:
  - "GET /api/portfolio/history returns a bare list of {total_value, recorded_at} (assumption A6, costly to change after Phase 5)"
  - "History window is bounded in SQL at now minus 24 hours (T-02-09)"
  - "Held ticker with no cached price is valued at avg_cost (assumption A2)"

requirements-completed:
  - PORT-01
  - PORT-02
  - PORT-03
  - TEST-02

coverage:
  - id: D1
    description: "GET /api/portfolio returns the four top-level keys and seven per-position fields after a buy"
    requirement: PORT-01
    verification:
      - kind: integration
        ref: "backend/tests/api/test_portfolio_read_api.py#test_get_portfolio_after_buy_tracer"
        status: pass
    human_judgment: false
  - id: D2
    description: "Loss scenario matches hand calculation over the service and HTTP: cash 8250.0, total 9600.0, unrealized -300.0, pct_change -0.181818"
    requirement: PORT-02
    verification:
      - kind: unit
        ref: "backend/tests/services/test_valuation.py#test_loss_scenario_hand_calculated"
        status: pass
      - kind: integration
        ref: "backend/tests/api/test_portfolio_read_api.py#test_get_portfolio_hand_loss_over_http"
        status: pass
    human_judgment: false
  - id: D3
    description: "History returns only the last 24 hours, oldest first, as a bare two-key list; a trade adds one row"
    requirement: PORT-03
    verification:
      - kind: unit
        ref: "backend/tests/services/test_history.py#test_history_24h_window_oldest_first"
        status: pass
      - kind: integration
        ref: "backend/tests/api/test_portfolio_history_api.py#test_history_window_excludes_25h_and_includes_23h"
        status: pass
    human_judgment: false

duration: 10min
completed: 2026-11-19
status: complete
---

# Phase 2 Plan 02: Portfolio Read Path Summary

**GET /api/portfolio and GET /api/portfolio/history wired to the shared valuation helper, with hand-calculated loss-scenario tests and a 24 hour window bounded in SQL.**

## Performance

- **Duration:** about 10 min
- **Tasks:** 3 (1 tracer, 2 auto)
- **Files:** 6 (4 created, 2 modified)
- **Commits:** 3 task commits

## Accomplishments

- Tracer: GET /api/portfolio after one buy through the real app returns cash 9000.0, total 10000.0 and one AAPL position with zero P&L.
- Valuation pinned with 7 service tests: empty portfolio, the loss scenario (cash 8250.0, total 9600.0, unrealized -300.0, pct_change -0.181818), gain scenario, avg_cost fallback, ticker ordering, fully sold position absent, and latest snapshot equal to portfolio total.
- get_history and its route: rows from the last 24 hours, oldest first. Window tests place rows 23 and 25 hours old.
- Mutation evidence: dividing pct_change by the current price failed `test_loss_scenario_hand_calculated` (1 failed, 6 deselected). Changing the window to 48 hours failed `test_history_24h_window_oldest_first` and `test_history_window_excludes_25h_and_includes_23h` (2 failed, 3 deselected). Both files restored with no diff.

## Task Commits

1. **Task 1: Tracer, GET /api/portfolio after a buy** - `c54a7ad` (feat)
2. **Task 2: Valuation unit tests** - `e730905` (test)
3. **Task 3: History query, route and read tests** - `9941629` (feat)

## Verification

- Full suite: 278 passed (264 baseline + 1 + 7 + 6). Ruff clean on app/ and tests/. `git diff` on `backend/app/market` and `backend/tests/market` empty. Route count `@router.get` is 2.

## Deviations from Plan

None - plan executed exactly as written.

**Total deviations:** 0.

## Assumptions carried

A1 (field names, fractional pct_change), A2 (avg_cost fallback), A6 (bare list history shape), A10 (window boundary not contractual) and A11 (cash and positions read in separate statements) took effect as written.

## Issues Encountered

None. Git printed LF-to-CRLF warnings on commit (Windows autocrlf), informational only.

## Known Stubs

None.

## Threat Flags

None. The two GET endpoints are the surface in the plan's threat model (T-02-09 to T-02-11).

## Next Phase Readiness

Ready for 02-03: the snapshot loop can reuse record_snapshot; history already serves the P&L chart shape.

## Self-Check: PASSED

All four created test files exist and commits c54a7ad, e730905 and 9941629 are ancestors of HEAD. Acceptance criteria re-run: route count 2, `timedelta(hours=24)` count 1, both mutations failed their guards, and the service file shows no diff after restore.
