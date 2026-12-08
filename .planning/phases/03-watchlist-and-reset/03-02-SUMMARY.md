---
phase: 03-watchlist-and-reset
plan: 02
subsystem: api
tags: [fastapi, sqlite, reset, market-tracking]
requires:
  - phase: 03-watchlist-and-reset
    provides: add_ticker, remove_ticker, list_watchlist and the watchlist routes (plan 03-01)
  - phase: 02-portfolio-and-trading
    provides: execute_trade, sync_tracked, frozen_client fixtures, AppError envelope
provides:
  - reset_portfolio shared service and the CLEARED table tuple
  - POST /api/portfolio/reset returning {cash_balance: 10000.0}
affects: [06 chat, 05 frontend reset action, 07 e2e tests]
actuals:
  tokens: 4300
  tasks: 3
  commits: 3
plan_head_before: a9158358176036e6644a8b359e1aa51a45f4e96c
plan_head_after: 825c3675eab5fb42e9d2deb2434d7873d0bc2ef2
tech-stack:
  added: []
  patterns:
    - "one db.write() block with no await or read inside; sync_tracked in a finally after it"
    - "table names only from a module constant, user id as a ? parameter"
key-files:
  created:
    - backend/app/services/reset.py
    - backend/tests/services/test_reset.py
    - backend/tests/api/test_reset_api.py
  modified:
    - backend/app/routes/portfolio.py
key-decisions:
  - "Reset returns 200 with the single key cash_balance (assumptions A2, A7)"
  - "Reset records no snapshot; history is empty right after a reset (assumption A3)"
  - "The route handler is named post_reset so it does not shadow the imported service function"
requirements-completed: [RESET-01, RESET-02, CHAT-08]
duration: 12 min
completed: 2026-11-19
status: complete
coverage:
  - id: D1
    description: "POST /api/portfolio/reset returns 200 {cash_balance: 10000.0} and clears positions, trades, snapshots and chat"
    requirement: RESET-01
    verification:
      - kind: integration
        ref: "backend/tests/api/test_reset_api.py#test_reset_clears_state_over_http"
        status: pass
      - kind: unit
        ref: "backend/tests/services/test_reset.py#test_reset_clears_positions_and_trades"
        status: pass
    human_judgment: false
  - id: D2
    description: "Watchlist restored to the ten defaults in seed order and the source tracks exactly the wanted set"
    requirement: RESET-02
    verification:
      - kind: unit
        ref: "backend/tests/services/test_reset.py#test_reset_restores_watchlist_and_tracking"
        status: pass
      - kind: integration
        ref: "backend/tests/api/test_reset_api.py#test_reset_restores_watchlist_and_tracking_over_http"
        status: pass
    human_judgment: false
  - id: D3
    description: "Chat history is cleared by reset"
    requirement: CHAT-08
    verification:
      - kind: unit
        ref: "backend/tests/services/test_reset.py#test_reset_clears_chat_history"
        status: pass
    human_judgment: false
  - id: D4
    description: "A failure inside the reset block rolls back every table and the tracked set still matches the database"
    requirement: RESET-01
    verification:
      - kind: unit
        ref: "backend/tests/services/test_reset.py#test_reset_rolls_back_when_seed_fails"
        status: pass
    human_judgment: false
  - id: D5
    description: "Live uvicorn run: reset over real HTTP and clean shutdown with no traceback"
    requirement: RESET-01
    human_judgment: true
    rationale: "Task 3 human-check; deferred to the end-of-phase verifier, not run here"
---

# Phase 3 Plan 02: Reset Summary

Atomic `POST /api/portfolio/reset`: one write block deletes positions, trades, snapshots, chat and watchlist rows, restores cash to `STARTING_CASH` and re-seeds the ten defaults, then `sync_tracked` re-syncs the market source in a `finally`.

## Accomplishments

- Tracer: reset end to end over HTTP with a trade, an extra ticker and the tracked set (`eed4829`).
- 6 service tests: clears, no snapshot recorded, chat cleared, cash exact, watchlist and tracking restored, rollback on seed failure (`2f4249d`).
- 7 further HTTP tests: body and 200 status, full ROADMAP criterion 4 over HTTP, restore over HTTP, empty history, idempotent second reset, POST-only route with the 405 envelope, shared-service identity (`825c367`).
- Tests added: 14 (6 + 8). Suite is 337 collected; ruff clean; `app/market` and `tests/market` untouched.

## Verification

- A1 signature check: all greps returned 1 and the `execute_trade` parameter lines matched before any write.
- Tracer test run RED first (404 before the route existed), then green.
- Task 2 service tests were green on first run because the implementation landed in Task 1; there was no separate RED for them. The mutation check below is the evidence they bite.
- Mutation check on the `finally` re-sync (replaced `await sync_tracked(db, source)` with `pass`, run after the Task 2 commit): `test_reset_restores_watchlist_and_tracking` FAILED with extra `PYPL` and missing `GOOGL` in the tracked set. Reverted with `git checkout`; `git diff --quiet` printed 0.
- Full suite: 336 passed, 1 failed on a pre-existing flaky test (see Deferred Issues). Two further full runs earlier in the plan showed 324/323 passed depending on that flake.

## Pending human verification

Task 3 live smoke (uvicorn on a temporary `DB_PATH`: POST PYPL, POST trade, POST reset, GET portfolio and watchlist, Ctrl+C; expect 200 with cash 10000.0, ten defaults, no traceback on shutdown) was not run. `workflow.human_verify_mode` is `end-of-phase`, so the verifier harvests it.

## Deviations from Plan

None - plan executed exactly as written.

## Deferred Issues

`tests/services/test_valuation.py::test_latest_snapshot_matches_valuation` is flaky and pre-existing. Measured: fails 3/30 in isolation, 2/6 in the full suite without this plan's new test file, 2/6 with it. This plan does not touch the test or the code it covers. A tied `recorded_at` timestamp on the Windows clock is the suspected cause but is unproven. Details are in `.planning/phases/03-watchlist-and-reset/deferred-items.md`. The orchestrator's baseline of "323 passed" held only on a lucky run, so a full-suite failure here may be this flake, not a regression.

## Known Stubs

None.

## Threat Flags

None. The new endpoint is the one in the plan's threat model; T-03-10 (no auth on reset) is the accepted risk A6. Table names come only from the `CLEARED` constant and the user id is a bound parameter.

## Self-Check: PASSED

- Created files exist: `backend/app/services/reset.py`, `backend/tests/services/test_reset.py`, `backend/tests/api/test_reset_api.py`.
- Commits `eed4829`, `2f4249d`, `825c367` are on `finally-gsd`; `git rev-list --count a915835..HEAD` = 3.
- Task 3 acceptance: 8 passed in `test_reset_api.py`, no duplicate test basenames, market directories unchanged.
