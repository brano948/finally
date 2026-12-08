---
phase: 02-portfolio-trading-and-snapshots
plan: 05
subsystem: api
tags: [fastapi, sqlite, transactions, error-handling, gap-closure, pytest]

requires:
  - phase: 02-portfolio-trading-and-snapshots
    provides: insert_snapshot and unpriced_tickers from plan 02-04
provides:
  - execute_trade writes its snapshot inside the trade transaction
  - fill rejects a cached price of zero or less with market_unavailable
  - catch-all handler returning the contract 500 body and logging the traceback
affects: [03 watchlist and reset, 06 chat (callers of execute_trade)]

actuals:
  tokens: 2700
  tasks: 3
  commits: 3
plan_head_before: bb1455956f5d10de634e393526d1866936e53e58
plan_head_after: ddb7d1beccab74f8aed6c0fcf239f48eac880ece

tech-stack:
  added: []
  patterns:
    - "One commit covers the trade and its snapshot; the loop path keeps its own write block via record_snapshot"
    - "The catch-all handler sits outside STATUS and returns a fixed detail; exception text goes to the log only"

key-files:
  created:
    - backend/tests/api/test_unexpected_error.py
    - .planning/phases/02-portfolio-trading-and-snapshots/deferred-items.md
  modified:
    - backend/app/services/portfolio.py
    - backend/app/errors.py
    - backend/tests/services/test_portfolio.py
    - backend/tests/api/test_portfolio_api.py

key-decisions:
  - "Snapshot written inside the trade transaction; supersedes assumption A7 (02-01-PLAN line 156, 02-03-PLAN line 92)"
  - "insert_snapshot keeps its unpriced-holding skip so an unrelated unpriced holding never fails a valid trade"
  - "A cached price of zero or less is market_unavailable (no new error code)"
  - "Catch-all handler is not added to STATUS; test_status_map_values stays green"

requirements-completed:
  - TRADE-01
  - TRADE-08
  - SNAP-02
  - API-01

coverage:
  - id: D1
    description: "A snapshot failure rolls back cash, position and trade together"
    requirement: TRADE-08
    verification:
      - kind: unit
        ref: "backend/tests/services/test_portfolio.py#test_snapshot_failure_rolls_back_trade"
        status: pass
    human_judgment: false
  - id: D2
    description: "A trade with another unpriced holding still succeeds, writes no snapshot and logs the skip"
    requirement: SNAP-02
    verification:
      - kind: unit
        ref: "backend/tests/services/test_portfolio.py#test_unpriced_other_holding_trade_succeeds_without_snapshot"
        status: pass
    human_judgment: false
  - id: D3
    description: "A buy at a zero cached price is rejected with market_unavailable (HTTP 502) and changes no state"
    requirement: TRADE-01
    verification:
      - kind: unit
        ref: "backend/tests/services/test_portfolio.py#test_zero_cached_price_rejected_without_state_change"
        status: pass
      - kind: integration
        ref: "backend/tests/api/test_portfolio_api.py#test_zero_cached_price_buy_502"
        status: pass
    human_judgment: false
  - id: D4
    description: "An unhandled exception returns 500 with the contract body, logs the traceback and does not echo the exception text"
    requirement: API-01
    verification:
      - kind: integration
        ref: "backend/tests/api/test_unexpected_error.py#test_unhandled_error_returns_contract_500"
        status: pass
    human_judgment: false

duration: 12min
completed: 2026-11-19
status: complete
---

# Phase 2 Plan 05: Trade-Path Gap Closure Summary

**The trade's snapshot now commits or rolls back with the trade, a zero cached price can no longer create a zero-cost position, and unhandled exceptions return the contract 500 body with the traceback logged server-side.**

## Performance

- **Duration:** about 12 min
- **Started:** 2026-11-19T11:53:02Z
- **Tasks:** 3 (1 tracer, 2 auto)
- **Files:** 6 (2 created, 4 modified, including deferred-items.md)
- **Commits:** 3 task commits

## Accomplishments

- WR-01: `execute_trade` calls `insert_snapshot(conn, cache)` after `insert_trade` inside the write block and no longer calls `record_snapshot` after commit. A snapshot failure rolls back cash, position and trade, so a client retry after the 500 cannot execute twice. `record_snapshot` remains for the loop.
- WR-03: the fill guard is `price is None or price <= 0`, raising `market_unavailable` (502) before any write.
- WR-02: `unexpected_error_handler` in `errors.py` logs with `logger.exception` and returns `{"error": "internal_error", "detail": "unexpected server error"}` with 500. Registered for `Exception`; `STATUS` is unchanged. The lifespan failure test still passes, so startup errors still propagate.
- RED evidence (each before the fix):
  - Task 1: `test_snapshot_failure_rolls_back_trade` failed with `assert 9000.0 == 10000.0`. The characterization test was GREEN on the 02-04 tree, as planned.
  - Task 2: both zero-price tests failed with `ZeroDivisionError` from the snapshot valuation (service test and HTTP test).
  - Task 3: the catch-all test failed with `JSONDecodeError` (plain-text 500 body).
- Mutation evidence (each restored and diffed identical to the GREEN state):
  - Skip branch removed from `insert_snapshot`: characterization test failed with `AppError` raised in `value_position`.
  - `price is None` only: both zero-price tests failed (`2 failed`).
  - Exception registration removed: catch-all test failed (`1 failed`).

## Task Commits

1. **Task 1: Snapshot inside the trade transaction (tracer)** - `188ca30` (fix)
2. **Task 2: Reject a zero or negative cached price** - `09d8ec0` (fix)
3. **Task 3: Contract 500 body for unhandled errors** - `ddb7d1b` (fix)

## Files Created/Modified

- `backend/app/services/portfolio.py` - snapshot in the trade transaction; price guard
- `backend/app/errors.py` - logger, `unexpected_error_handler`, registration, docstring
- `backend/tests/services/test_portfolio.py` - three added tests
- `backend/tests/api/test_portfolio_api.py` - `test_zero_cached_price_buy_502`
- `backend/tests/api/test_unexpected_error.py` - new, bare-app catch-all test
- `.planning/phases/02-portfolio-trading-and-snapshots/deferred-items.md` - pre-existing flake record

## Decisions Made

See key-decisions. No departure from the plan's four design decisions.

## Deviations from Plan

None - plan executed exactly as written.

Measurement notes (not deviations): the HEAD baselines in the acceptance criteria all matched (record_snapshot call 1, insert_snapshot call sites 1, test counts 291/293/295/296).

**Total deviations:** 0.

## Supersedes

Reverses assumption A7 in 02-01-PLAN.md (line 156) and the "A7 (unchanged)" note in 02-03-PLAN.md (line 92) for the trade path. Plan files are not edited. A9 (no idempotency key) is unchanged; the executed-then-500 case it exposed is removed.

## Issues Encountered

- A pre-existing flaky test, `tests/services/test_valuation.py::test_latest_snapshot_matches_valuation`, failed intermittently (about 1 run in 5). It failed once on the bb14559 baseline before any edit, so it is not caused by this plan. Evidence points to equal `recorded_at` values: 200,000 consecutive `datetime.now(UTC)` calls returned only 455 distinct values on this host, so `ORDER BY recorded_at DESC LIMIT 1` can pick an earlier snapshot among three quick trades (the failing value 10200.0 is the second snapshot). Several consecutive full runs ended at `296 passed`. Not fixed (out of scope); recorded in `deferred-items.md`.
- Rows with `avg_cost` 0 created before this plan are not repaired; no migration planned (flagged in the plan).
- Git printed LF-to-CRLF warnings (autocrlf), informational only.

## Known Stubs

None.

## Threat Flags

None. T-02-19, T-02-20 and T-02-21 are mitigated by the tests above; T-02-22 is accepted as planned.

## Next Phase Readiness

Phase 02 gap-closure plans are complete. Deferred review items WR-04, WR-05, WR-06 and IN-01 to IN-10 are untouched; WR-05 and WR-06 should be revisited before Phase 3 and Phase 6 add more callers of `execute_trade`. The snapshot-ordering flake should be fixed with a tie-breaker or monotonic timestamp before relying on the suite in CI. The manual uvicorn Ctrl+C shutdown check from 02-VERIFICATION.md remains open.

## Self-Check: PASSED

`test_unexpected_error.py` and `deferred-items.md` exist; commits 188ca30, 09d8ec0 and ddb7d1b are ancestors of HEAD. Plan-level verification: collected 296, `296 passed` (after one run hit the pre-existing flake), ruff clean, `git diff` on `backend/app/market` and `backend/tests/market` empty, STATUS unchanged.
