---
phase: 02-portfolio-trading-and-snapshots
reviewed: 2026-11-19T00:00:00Z
depth: standard
files_reviewed: 9
files_reviewed_list:
  - backend/app/errors.py
  - backend/app/services/portfolio.py
  - backend/tests/api/test_portfolio_api.py
  - backend/tests/api/test_portfolio_read_api.py
  - backend/tests/api/test_snapshot_startup.py
  - backend/tests/api/test_unexpected_error.py
  - backend/tests/services/test_portfolio.py
  - backend/tests/services/test_snapshots.py
  - backend/tests/services/test_valuation.py
findings:
  critical: 0
  warning: 1
  info: 3
  total: 4
  necessity: 1
status: issues_found
---

# Phase 2: Code Review Report (gap-closure re-review, plans 02-04 and 02-05)

**Reviewed:** 2026-11-19T00:00:00Z
**Depth:** standard
**Files Reviewed:** 9
**Status:** issues_found

## Summary

I re-reviewed the fixes for the earlier CR-01, WR-01, WR-02 and WR-03 findings. All four are implemented correctly:

- `insert_snapshot` skips while a held ticker is unpriced.
- `value_position` raises `market_unavailable`.
- The snapshot is written inside the `db.write()` transaction, so a snapshot failure rolls back the trade.
- Fills at a price of zero or less are rejected before any write.
- Unhandled exceptions return the contract 500 body.

I ran `tests/services` and `tests/api` (94 passed) and `ruff check` (clean). I also confirmed that the Starlette `ServerErrorMiddleware` sends the 500 body and then re-raises.

I found no critical issues. One warning is a stuck state that fix (b) creates and the plan did not cover. Three info items follow. The known and deferred items (the flaky `test_latest_snapshot_matches_valuation`, WR-04, WR-05, WR-06, IN-01 to IN-10) are not re-reported.

This file replaces the earlier review, which is in git history. The deferred-items IDs refer to that earlier text.

## Warnings

### WR-01: A held ticker that can never be priced leaves the portfolio endpoint at 502 and the position unsellable

**File:** `backend/app/services/portfolio.py:127-131` (raise), `:45` with `backend/app/services/pricing.py:16-24` (sell path)
**Issue:** `value_position` now raises `market_unavailable` for any held ticker with no cached price, so `GET /api/portfolio` returns 502 for the whole portfolio. Plan 02-04 (T-02-18) accepted this for a temporary outage. It did not consider the case where the price never returns.

With the Massive source, this happens when a held ticker is delisted or has no snapshot data. `parse_snapshot` returns None, and `_poll_once` logs "no price in snapshot" and never writes the cache. The user's only exit is to sell the position. `execute_trade` calls `ensure_price`, and `validate_ticker` returns False for a ticker with no price data. That raises `unknown_ticker` (404), so the sell is rejected. The portfolio then returns 502 on every read, the snapshot loop skips every 30 seconds, and the P&L chart stops. Only `POST /api/portfolio/reset` (not built yet) recovers it. A ticker priced at bootstrap and later dropped by the provider ends up in the same state.

Evidence: `massive_client.py:150-160` (`validate_ticker` returns False on no quote) and `:192-205` (`_poll_once` skips tickers with no quote).
**Fix:** Pick one of these.
- Let a sell of a held ticker bypass price validation when no price exists, and settle it at `avg_cost`. This is a business decision.
- Make `get_portfolio` return the priced positions plus an explicit `unpriced: [tickers]` field and a total flagged as incomplete, instead of failing the whole response.
- At minimum, record the stuck state in `deferred-items.md` and the Phase 5 notes, together with the reset-only recovery path.

## Info

### IN-01: The price-validity guard is applied only on the fill path

**File:** `backend/app/services/portfolio.py:49` versus `:130` and `:179-182`
**Issue:** `execute_trade` rejects `price is None or price <= 0`. `value_position` and `unpriced_tickers` test only `is None`. A cached price of 0 (or a negative price) for a held ticker values the position at zero. `insert_snapshot` then writes a snapshot that drops the position's value, which is the same kind of fabricated figure that CR-01 removed.

NaN passes `price <= 0` (it evaluates False). I checked how SQLite handles it: the NaN is stored as NULL. A NaN fill price would reach `UPDATE users_profile SET cash_balance = NULL` and fail on the NOT NULL constraint. The result is a 500 and a rollback, not `market_unavailable`. Neither case is reachable today. The simulator is always positive, and `parse_snapshot` drops falsy prices. They are still the same invalidity class that WR-03 targeted.
**Fix:** Use one helper for all three sites, for example `def is_priced(p): return p is not None and p > 0`. `not p > 0` also rejects NaN. Use it in `execute_trade`, `value_position` and `unpriced_tickers`.

### IN-02: Necessity: the unhandled-error handler's traceback log duplicates uvicorn's log

**File:** `backend/app/errors.py:53`
**Category:** necessity
**Issue:** `logger.exception("unhandled error", exc_info=exc)` logs a traceback that is already logged. `ServerErrorMiddleware.__call__` sends the handler's response and then re-raises ("We always continue to raise the exception", Starlette source). Uvicorn's `h11_impl.py:414` and `httptools_impl.py:420` log that re-raised exception as "Exception in ASGI application". PLAN section 11 specifies uvicorn as the server, so in production every 500 produces two tracebacks. The handler is still needed for the contract body. Only the logging is redundant. This rests on judgment: another server may not log, and the explicit log is deterministic and testable.
**Fix:** Either drop the `logger.exception` call and rely on the server log, or keep it and accept the duplicate. Document the choice in the docstring.

### IN-03: Test hygiene: no-op `commit()` calls, raw-connection writes, and untested branches

**File:** `backend/tests/services/test_snapshots.py:66-70`, `backend/tests/api/test_snapshot_startup.py:17-21`, `backend/tests/services/test_portfolio.py:261-269`
**Issue:**
1. `Database.connect` opens with `autocommit=True`, so `db.conn.commit()` does nothing. It reads as if it were needed, and the inserts also bypass `db.write()` and its lock.
2. `test_snapshot_skipped_when_held_ticker_unpriced` checks only the row count. It does not assert the "snapshot skipped" warning, so a silent skip would pass.
3. The `price <= 0` branch is tested only for exactly 0.0 on a buy. A negative price and the sell path are untested.
**Fix:** Remove the `commit()` calls, or use `async with db.write()` as `test_portfolio.py:247` does. Add `caplog` assertions to the skip test. Parametrize the zero-price test over 0.0 and -1.0 for both sides.

---

_Reviewed: 2026-11-19T00:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
