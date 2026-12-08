---
phase: 02-portfolio-trading-and-snapshots
plan: 04
subsystem: api
tags: [fastapi, sqlite, snapshots, valuation, gap-closure, pytest]

requires:
  - phase: 02-portfolio-trading-and-snapshots
    provides: record_snapshot, value_position and the snapshot loop from plans 02-01 to 02-03
provides:
  - insert_snapshot(conn, cache) guard that skips and logs while a held ticker is unpriced
  - unpriced_tickers helper
  - value_position raising AppError market_unavailable instead of valuing at avg_cost
  - GET /api/portfolio returning 502 market_unavailable while a held ticker is unpriced
affects: [02-05 trade-path snapshot, 05 frontend portfolio fetch handling of 502]

actuals:
  tokens: 1800
  tasks: 2
  commits: 2
plan_head_before: 94e141ee444372aff9abc159aafd078a30583ac6
plan_head_after: 0ae56dc7e09566578338b38767d78934a755f399

tech-stack:
  added: []
  patterns:
    - "One snapshot guard (insert_snapshot) checks unpriced holdings before any valuation, so the valuation raise never reaches the snapshot path"
    - "Valuation never substitutes cost basis for a missing price; the read path fails closed with a contract error"

key-files:
  created:
    - backend/tests/api/test_snapshot_startup.py
  modified:
    - backend/app/services/portfolio.py
    - backend/tests/services/test_snapshots.py
    - backend/tests/services/test_valuation.py
    - backend/tests/api/test_portfolio_read_api.py

key-decisions:
  - "Read path raises market_unavailable (HTTP 502) for an unpriced held ticker; supersedes assumption A2 and the 02-02 avg_cost truth"
  - "insert_snapshot checks unpriced holdings before total_unrounded, so one guard serves the loop now and the trade path in 02-05"

requirements-completed:
  - PORT-01
  - PORT-02
  - SNAP-01
  - TEST-02

coverage:
  - id: D1
    description: "A failed first market poll with a held position writes no snapshot row through the real lifespan"
    requirement: SNAP-01
    verification:
      - kind: integration
        ref: "backend/tests/api/test_snapshot_startup.py#test_failed_startup_poll_writes_no_snapshot_row"
        status: pass
    human_judgment: false
  - id: D2
    description: "record_snapshot skips and leaves the row count unchanged when a held ticker is unpriced; the empty portfolio still writes cash"
    requirement: SNAP-01
    verification:
      - kind: unit
        ref: "backend/tests/services/test_snapshots.py#test_snapshot_skipped_when_held_ticker_unpriced"
        status: pass
      - kind: unit
        ref: "backend/tests/services/test_snapshots.py#test_snapshot_with_no_positions_equals_cash"
        status: pass
    human_judgment: false
  - id: D3
    description: "value_position and GET /api/portfolio refuse to present avg_cost as a live price (raise, 502 market_unavailable)"
    requirement: PORT-01
    verification:
      - kind: unit
        ref: "backend/tests/services/test_valuation.py#test_position_without_cached_price_raises_market_unavailable"
        status: pass
      - kind: integration
        ref: "backend/tests/api/test_portfolio_read_api.py#test_get_portfolio_unpriced_held_ticker_502"
        status: pass
    human_judgment: false
  - id: D4
    description: "Frontend tolerance of a 502 from GET /api/portfolio during a market outage"
    human_judgment: true
    rationale: "Frontend is untouched in this plan; flagged for Phase 5"

duration: 3min
completed: 2026-11-19
status: complete
---

# Phase 2 Plan 04: Unpriced Holding Snapshot Guard Summary

**CR-01 closed: no portfolio snapshot is written while a held ticker is unpriced, and value_position raises market_unavailable (502 over HTTP) instead of presenting avg_cost as a live price.**

## Performance

- **Duration:** about 3 min
- **Tasks:** 2 (1 tracer, 1 auto)
- **Files:** 5 (1 created, 4 modified)
- **Commits:** 2 task commits

## Accomplishments

- Tracer: `insert_snapshot(conn, cache)` in `portfolio.py` logs one `snapshot skipped, no price for held tickers: ...` warning and returns when any held ticker has no cached price. The check runs before `total_unrounded`. `record_snapshot` now calls it inside its write block. `snapshots.py` is unchanged.
- Tracer test goes through the real lifespan with a source whose `start` leaves the cache empty (the failed first poll), waits on a completion marker from a spy around the real `record_snapshot` (no fixed sleep), and asserts zero snapshot rows plus the warning in the log.
- `value_position` no longer falls back to avg_cost; it raises `AppError("market_unavailable", "no price for <ticker>, retry")`. `GET /api/portfolio` returns 502 `market_unavailable`.
- The avg_cost fallback test is replaced by a raises test; an HTTP 502 test is added.
- RED evidence (before any application change):
  - Startup test: `assert [<sqlite3.Row ...>] == []` (one row where zero expected). Service test: `assert 1 == 0` (count changed).
  - Valuation test failed with no exception raised; the HTTP test failed with `assert 200 == 502`.
- Mutation evidence:
  - Skip branch removed from `insert_snapshot`: `test_failed_startup_poll_writes_no_snapshot_row` failed (`1 failed`).
  - avg_cost fallback re-added: both the raises test and the 502 test failed (`2 failed, 8 passed`).
  - Both files restored byte-identical to the GREEN state (verified with `diff`).

## Task Commits

1. **Task 1: Snapshot guard for unpriced holdings (tracer)** - `d8fff84` (fix)
2. **Task 2: value_position raises market_unavailable instead of avg_cost** - `0ae56dc` (fix)

## Verification

- Plan-level: collected 291, `291 passed`, ruff clean, `git diff` on `backend/app/market` and `backend/tests/market` empty.
- Task 1 verify (`7 passed`, ruff, market diff) printed CR01-SNAPSHOT-GUARD-OK, re-run as the tracer gate before Task 2.
- Task 2 verify (`10 passed`, ruff, market diff) printed CR01-READ-PATH-OK.
- Existing guards still pass unchanged: `test_snapshot_with_no_positions_equals_cash`, `test_rows_ordered_by_recorded_at`, `test_get_portfolio_after_buy_tracer`, `test_empty_portfolio_values_cash_only`, `test_positions_listed_by_ticker`.

## Deviations from Plan

None - plan executed exactly as written.

Minor note: the Task 2 acceptance criterion `grep -c market_unavailable` expects 2 in `portfolio.py`. My first docstring wording mentioned the code a third time, so I reworded it to "raise AppError when the cache has none" and the count is 2.

**Total deviations:** 0.

## Supersedes

This plan reverses assumption A2 (avg_cost valuation of an unpriced holding) recorded in 02-01-PLAN.md and the truth at 02-02-PLAN.md line 32. Those plan files are not edited.

## Issues Encountered

None. Git printed LF-to-CRLF warnings on commit (Windows autocrlf), informational only.

## Known Stubs

None.

## Threat Flags

None. T-02-16 (history integrity) is mitigated by the guard and the tracer test. T-02-17 and T-02-18 are accepted as planned.

## Next Phase Readiness

Plan 02-05 can move the same `insert_snapshot` call into the trade transaction and keep the skip. Flag for Phase 5: while a held ticker is unpriced, `GET /api/portfolio` returns 502 for the whole portfolio, so the frontend must tolerate it. Deferred review items WR-04, WR-05, WR-06 and IN-01 to IN-10 are untouched; WR-05 and WR-06 must be revisited before Phase 3 adds callers of `execute_trade`.

## Self-Check: PASSED

`test_snapshot_startup.py` exists, and commits d8fff84 and 0ae56dc are ancestors of HEAD. All acceptance criteria re-run and pass; both mutations failed their guards and left no diff.
