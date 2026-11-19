---
phase: 02-portfolio-trading-and-snapshots
plan: 01
subsystem: api
tags: [fastapi, sqlite, trading, error-contract, pytest]

requires:
  - phase: 01-backend-foundation
    provides: Database.write() lock and transaction, PriceCache, MarketDataSource, lifespan owning cache/source/db
provides:
  - POST /api/portfolio/trade filling market orders at the cache price
  - Shared execute_trade service function (REST now, chat later)
  - Error contract module (AppError, STATUS map, three handlers)
  - Ticker and quantity normalisation, Massive pricing gate, sync_tracked restored
  - get_portfolio and record_snapshot valuation helpers (read routes land in 02-02)
  - FrozenSource test double and make_source fixture
affects: [02-02 read path, 02-03 snapshot loop, 03 watchlist and reset, 06 chat]

actuals:
  tokens: 9330
  tasks: 3
  commits: 3
plan_head_before: 62d1f0736adb68a52509c8bb95a50da58ca90e55
plan_head_after: 9fe6e9ed6872223d8e5c697a995d4c7464245194

tech-stack:
  added: []
  patterns:
    - "Reads inside db.write() go through the yielded conn, and all reads precede writes in each apply function"
    - "sync_tracked awaited in a finally clause after the write block"
    - "One valuation helper (total_unrounded) parameterised by a fetch function, shared by get_portfolio and record_snapshot"

key-files:
  created:
    - backend/app/errors.py
    - backend/app/services/tickers.py
    - backend/app/services/pricing.py
    - backend/app/services/portfolio.py
    - backend/app/routes/portfolio.py
    - backend/tests/api/test_portfolio_api.py
    - backend/tests/api/test_errors.py
    - backend/tests/services/conftest.py
    - backend/tests/services/test_portfolio.py
    - backend/tests/services/test_tickers.py
  modified:
    - backend/app/main.py
    - backend/app/services/tracking.py
    - backend/tests/conftest.py
    - backend/tests/api/conftest.py
    - backend/tests/api/test_health.py

key-decisions:
  - "Trade success returns HTTP 200 with id, ticker, side, quantity, price, executed_at (assumption A5, costly to change)"
  - "Trades are not idempotent: each accepted POST executes (assumption A9, pinned by test_repeated_buy_creates_new_trade_rows)"
  - "Massive BadResponse and urllib3 HTTPError map to 502 market_unavailable with a fixed generic detail; the upstream text is logged only"
  - "Snapshot is a separate transaction after the trade commits (assumption A7)"
  - "FrozenSource lives in tests/conftest.py so both tests/api and tests/services see it"

patterns-established:
  - "AppError(code, detail) raised in services; handlers in errors.py render the contract body"
  - "Service tests use a bare PriceCache and hand-calculated numbers; API tests use the FrozenSource injected via monkeypatching app.main.create_market_data_source"

requirements-completed:
  - API-01
  - API-02
  - TRADE-01
  - TRADE-02
  - TRADE-03
  - TRADE-04
  - TRADE-05
  - TRADE-06
  - TRADE-07
  - TRADE-08
  - TRADE-09
  - TRADE-10
  - SNAP-02
  - TEST-02

coverage:
  - id: D1
    description: "POST /api/portfolio/trade buys at the cache price, debits cash, creates the position and records one snapshot"
    requirement: TRADE-01
    verification:
      - kind: integration
        ref: "backend/tests/api/test_portfolio_api.py#test_buy_fills_at_cache_price_and_records_snapshot"
        status: pass
    human_judgment: false
  - id: D2
    description: "Weighted average, partial sell, full sell deletion and fractional dust match hand calculations"
    requirement: TRADE-06
    verification:
      - kind: unit
        ref: "backend/tests/services/test_portfolio.py#test_partial_sell_keeps_avg_cost"
        status: pass
    human_judgment: false
  - id: D3
    description: "Rejected trades and a failing insert leave cash, positions, trades and snapshots unchanged"
    requirement: TRADE-08
    verification:
      - kind: unit
        ref: "backend/tests/services/test_portfolio.py#test_trade_insert_failure_rolls_back_cash_and_position"
        status: pass
    human_judgment: false
  - id: D4
    description: "Error contract: 404, 405, missing field, empty body, non-ASCII ticker, NaN and Infinity all return JSON with error and detail"
    requirement: API-01
    verification:
      - kind: integration
        ref: "backend/tests/api/test_errors.py and test_portfolio_api.py#test_nan_and_infinite_quantity_400"
        status: pass
    human_judgment: false
  - id: D5
    description: "Massive BadResponse and MaxRetryError become 502 market_unavailable without upstream text; no-quote becomes 404"
    requirement: API-02
    verification:
      - kind: integration
        ref: "backend/tests/api/test_portfolio_api.py#test_massive_http_error_502_generic"
        status: pass
    human_judgment: false

duration: 25min
completed: 2026-11-19
status: complete
---

# Phase 2 Plan 01: Trade Path and Error Contract Summary

**POST /api/portfolio/trade fills market orders at the cache price through one shared execute_trade function, with a contract error body, Massive failure mapping, tracked-set re-sync and a snapshot after each committed trade.**

## Performance

- **Duration:** about 25 min
- **Tasks:** 3 (1 tracer, 2 auto)
- **Files:** 15 (10 created, 5 modified)
- **Commits:** 3 task commits

## Accomplishments

- Tracer: one buy of AAPL through the real app, cash 9000.0, position at avg_cost 100.0, one trade row, one snapshot row, six-key response body.
- Trade rules pinned with 23 service tests using hand-calculated numbers: weighted average (110.0), partial sell (cash 8250.0, avg_cost kept), full sell deleting the row, the 0.1 + 0.2 dust case, exact-cash boundary, concurrent buys giving exactly one fill, rollback when the trade insert fails after the cash update.
- Error contract over HTTP: 400, 404, 405 and 502 bodies all carry `error` and `detail`; NaN and Infinity quantities return 400 rather than 500; the 502 body never echoes the upstream text.
- sync_tracked restored and proven necessary: removing its await from the finally clause failed `test_sync_tracked_drops_fully_sold_offwatchlist_ticker` and `test_rejected_new_ticker_is_untracked` (2 failed, 21 passed); the line was restored with no diff.

## Task Commits

1. **Task 1: Tracer, buy AAPL end to end** - `9cf097f` (feat)
2. **Task 2: Trade rules, ticker and quantity rules, unit math** - `043147e` (test)
3. **Task 3: HTTP error bodies, status map, off-watchlist trades, Massive mapping** - `9fe6e9e` (test)

## Verification

- Full suite: 264 passed (212 baseline + 2 tracer-task tests = 214 at Task 1 gate, then 25 service and 25 API tests added). Ruff clean on app/ and tests/. `uv lock --check` clean. `git diff` on `backend/app/market` and `backend/tests/market` empty.
- Task 1 gate required exactly 214 passed: met.

## Deviations from Plan

None - plan executed exactly as written. Two small notes, neither a deviation from behaviour:

- The plan's acceptance count for Task 2 asked for at least 22 portfolio tests; 23 were written (the extra `test_get_portfolio_loss_after_sell_at_90` pins the PORT-02 hand-calculated numbers early against `get_portfolio`, which this plan introduces).
- `tests/services/test_tickers.py` uses two plain tests with loops (`test_ticker_normalisation`, `test_quantity_rules`) matching the plan's names, rather than parametrisation.

**Total deviations:** 0.

## Assumptions carried (from the plan, unchanged)

A5 (200 and six-key body), A7 (snapshot after commit), A8 (quantity rounding follows Python `round()`, no half-way case is pinned), A9 (no idempotency) took effect as written. A1 (field names `cash_balance`, `unrealized_pnl`, fractional `pct_change`) is now implemented in `get_portfolio` but not exposed over HTTP until plan 02-02.

## Issues Encountered

- `gsd_run` was not available as a shell function in the executor shell, so the protected-branch guard fell back to its name list (`finally-gsd` is not protected). No effect on results.
- Git printed LF-to-CRLF warnings on commit (Windows autocrlf). Informational only.

## Known Stubs

None.

## Threat Flags

None. The new HTTP surface (POST /api/portfolio/trade) is the one in the plan's threat model (T-02-01 to T-02-08).

## Next Phase Readiness

Ready for 02-02: `get_portfolio` and `total_unrounded` already exist in `services/portfolio.py`; the plan adds GET /api/portfolio, GET /api/portfolio/history and the valuation tests over HTTP.

## Self-Check: PASSED

All 13 created files exist on disk and commits 9cf097f, 043147e and 9fe6e9e are ancestors of HEAD. All three tasks' acceptance criteria were re-run and pass.
