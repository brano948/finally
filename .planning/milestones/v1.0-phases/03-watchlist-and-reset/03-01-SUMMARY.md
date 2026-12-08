---
phase: 03-watchlist-and-reset
plan: 01
subsystem: api
tags: [fastapi, sqlite, watchlist, market-tracking]
requires:
  - phase: 02-portfolio-and-trading
    provides: AppError, ensure_price, sync_tracked, execute_trade, frozen_client fixtures
provides:
  - list_watchlist, add_ticker, remove_ticker in one shared service module
  - GET, POST and DELETE under /api/watchlist
affects: [03-02 reset, 06 chat, 05 frontend watchlist]
actuals:
  tokens: 3600
  tasks: 3
  commits: 3
plan_head_before: 1bb0fe7c2298b1a4242d6ac8dbf1d7f6c3dcbc03
plan_head_after: 1ed87518a174853d0f86d2e5d61d66f6447a619a
tech-stack:
  added: []
  patterns:
    - "read-only duplicate check before price lookup, in-block check as race backstop"
    - "sync_tracked in a finally clause after the write block"
key-files:
  created:
    - backend/app/services/watchlist.py
    - backend/app/routes/watchlist.py
    - backend/tests/services/test_watchlist.py
    - backend/tests/api/test_watchlist_api.py
  modified:
    - backend/app/main.py
key-decisions:
  - "GET /api/watchlist returns a bare list; uncached tickers carry null in the five value keys"
  - "POST and DELETE return 200 with {ticker}; DELETE path segment is normalised like the body"
  - "A removed ticker that holds a position keeps streaming; an unheld one is untracked"
requirements-completed: [WATCH-01, WATCH-02, WATCH-03, WATCH-04, WATCH-05, WATCH-06, WATCH-07]
duration: 3 min
completed: 2026-11-19
status: complete
coverage:
  - id: D1
    description: "GET /api/watchlist lists the ten defaults in seed order with price and daily change; null for uncached"
    requirement: WATCH-01
    verification:
      - kind: unit
        ref: "backend/tests/services/test_watchlist.py#test_list_order_is_seed_order"
        status: pass
      - kind: integration
        ref: "backend/tests/api/test_watchlist_api.py#test_get_lists_ten_defaults_with_price_and_daily_change"
        status: pass
    human_judgment: false
  - id: D2
    description: "POST /api/watchlist adds a ticker; duplicate, malformed, unknown and market-error cases return the contract statuses"
    requirement: WATCH-02
    verification:
      - kind: integration
        ref: "backend/tests/api/test_watchlist_api.py#test_post_adds_ticker_then_get_lists_it"
        status: pass
      - kind: unit
        ref: "backend/tests/services/test_watchlist.py#test_add_duplicate_uncached_returns_duplicate_before_provider"
        status: pass
    human_judgment: false
  - id: D3
    description: "DELETE /api/watchlist/{ticker}; held tickers keep streaming, unheld tickers are untracked"
    requirement: WATCH-05
    verification:
      - kind: integration
        ref: "backend/tests/api/test_watchlist_api.py#test_held_ticker_keeps_price_after_delete"
        status: pass
      - kind: unit
        ref: "backend/tests/services/test_watchlist.py#test_remove_untracks_ticker_without_position"
        status: pass
    human_judgment: false
  - id: D4
    description: "REST routes and the future chat flow share one set of service functions"
    requirement: WATCH-07
    verification:
      - kind: unit
        ref: "backend/tests/api/test_watchlist_api.py#test_route_calls_shared_service"
        status: pass
    human_judgment: false
---

# Phase 3 Plan 01: Watchlist service and routes Summary

Watchlist list, add and remove in one shared service (`app/services/watchlist.py`) behind GET, POST and DELETE `/api/watchlist`, with market tracking re-synced in a `finally` after every write block.

## Accomplishments

- Tracer: POST PYPL then GET lists it with price 100.0 and the source tracks it (`8249f52`).
- `remove_ticker` plus 15 service tests covering order, null price, daily change, normalisation, duplicates (including the uncached-duplicate path that never reaches the provider), unknown ticker, held and unheld removal, and failed-add untracking (`ebe3788`).
- DELETE route and 12 HTTP contract tests: 200/400/404/502 statuses, 502 body free of upstream text, route registration and shared-service identity (`1ed8751`).
- Backend suite: 296 -> 323 passed (27 new), ruff clean, `app/market` and `tests/market` untouched.

## Verification

- A1 signature check: all eight greps returned 1 and the `execute_trade` parameter lines matched.
- Each new test was run RED first: tracer got 404; the service tests failed on `ImportError` for `remove_ticker`; six DELETE-dependent HTTP tests failed before the route existed.
- Mutation checks (run after the Task 2 commit, reverted with `git checkout`, `git diff --quiet` printed 0 each time):
  - `sync_tracked` in `remove_ticker` finally replaced by `pass`: `test_remove_untracks_ticker_without_position` FAILED.
  - `sync_tracked` in `add_ticker` finally replaced by `pass`: `test_failed_add_untracks_new_ticker` FAILED.
  - Read-only duplicate raise replaced by `pass`: `test_add_duplicate_uncached_returns_duplicate_before_provider` FAILED (provider error surfaced).

## Deviations from Plan

None - plan executed exactly as written. Mutation checks were run after the Task 2 commit as the plan specifies.

## Known Stubs

None.

## Threat Flags

None. New endpoints are the ones in the plan's threat model (T-03-01 to T-03-06); tickers reach SQL only as parameters.

## Self-Check: PASSED

- Created files exist: services/watchlist.py, routes/watchlist.py, tests/services/test_watchlist.py, tests/api/test_watchlist_api.py.
- Commits 8249f52, ebe3788, 1ed8751 are on `finally-gsd`; `git rev-list --count 1bb0fe7..HEAD` = 3.
- Full suite 323 passed, ruff clean, market directories unchanged.
