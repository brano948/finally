---
phase: 02-portfolio-trading-and-snapshots
reviewed: 2026-11-19T00:00:00Z
depth: standard
files_reviewed: 22
files_reviewed_list:
  - backend/app/errors.py
  - backend/app/main.py
  - backend/app/routes/portfolio.py
  - backend/app/services/portfolio.py
  - backend/app/services/pricing.py
  - backend/app/services/snapshots.py
  - backend/app/services/tickers.py
  - backend/app/services/tracking.py
  - backend/tests/api/conftest.py
  - backend/tests/api/test_errors.py
  - backend/tests/api/test_health.py
  - backend/tests/api/test_portfolio_api.py
  - backend/tests/api/test_portfolio_history_api.py
  - backend/tests/api/test_portfolio_read_api.py
  - backend/tests/api/test_shutdown.py
  - backend/tests/conftest.py
  - backend/tests/services/conftest.py
  - backend/tests/services/test_history.py
  - backend/tests/services/test_portfolio.py
  - backend/tests/services/test_snapshots.py
  - backend/tests/services/test_tickers.py
  - backend/tests/services/test_valuation.py
findings:
  critical: 1
  warning: 6
  info: 10
  total: 17
  necessity: 0
status: issues_found
---

# Phase 2: Code Review Report

**Reviewed:** 2026-11-19T00:00:00Z
**Depth:** standard
**Files Reviewed:** 22
**Status:** issues_found

## Summary

Reviewed the trade service, valuation, snapshot loop, lifespan wiring, error contract, ticker/quantity normalisation, the market-source glue (`ensure_price`, `sync_tracked`), the database layer, and all 22 backend source and test files in scope. Structural (fallow) findings were not supplied, and no external reviewer evidence was provided.

Verified as correct: weighted-average cost on buys, average cost kept on partial sells, full sell deleting the row, 4-dp quantity rounding, rollback of cash and position when the trade insert fails, the 24-hour history window and its string ordering, shutdown order (snapshot task, then source, then database), and the `{"error", "detail"}` shape for the handled error paths.

Main concerns:
1. A held position with no cached price is silently valued at its cost basis, and that wrong total is persisted to `portfolio_snapshots`. This is reachable through the documented Massive startup-failure path (CR-01).
2. An executed trade can return HTTP 500 if the post-commit snapshot fails, which invites a duplicate trade on retry (WR-01).
3. Unhandled exceptions escape the error contract (WR-02).
4. Several money-rule gaps: zero fill price, sub-cent overdraft tolerance (WR-03, WR-04).
5. The trade path's concurrency guarantees rest on an implicit "no await inside the write block" invariant, and the test that claims to guard overspend cannot fail if the lock is removed (WR-05, WR-06).

## Critical Issues

### CR-01: Held position without a cached price is valued at cost basis and persisted to snapshots

**File:** `C:/!Data/260720_CURSOR/projects/finally/backend/app/services/portfolio.py:124-127` (fallback), used by `total_unrounded` (139-143), `get_portfolio` (146-157) and `record_snapshot` (174-182)
**Issue:** `value_position` substitutes `avg_cost` when the cache has no price (`cache.get_price(...) or row["avg_cost"]`). The architecture says the cache covers every held ticker, so a missing price is a broken state that should be surfaced, not hidden. This state is reachable: `MassiveDataSource.start()` documents that "if the first poll fails the app still starts with an empty cache" (`backend/app/market/massive_client.py:98-103`). The lifespan then calls `snapshot_loop`, which immediately calls `record_snapshot`. Each 30-second snapshot during a Massive outage writes `cash + cost basis` as `total_value`. That row is persisted and feeds the P&L chart for 24 hours. `GET /api/portfolio` also reports `current_price = avg_cost`, `unrealized_pnl = 0` and `pct_change = 0` as if they were real quotes. The test `test_position_without_cached_price_uses_avg_cost` (`backend/tests/services/test_valuation.py:56-67`) pins this behaviour, so the suite enshrines it.
**Fix:** Do not persist a valuation that is missing prices, and do not present cost basis as a live price.

```python
def unpriced_tickers(cache: PriceCache, fetch) -> list[str]:
    """Held tickers with no cached price."""
    return [r["ticker"] for r in fetch(POSITIONS_SQL, (DEFAULT_USER,)) if cache.get_price(r["ticker"]) is None]

async def record_snapshot(db: Database, cache: PriceCache) -> None:
    async with db.write() as conn:
        fetch = lambda sql, p: conn.execute(sql, p).fetchall()
        if unpriced_tickers(cache, fetch):
            logger.warning("snapshot skipped: prices missing")
            return
        ...
```

In `value_position`, drop the `or row["avg_cost"]` fallback. Return `current_price: None` for that position and flag it, or raise `market_unavailable` on the read path. Update `test_position_without_cached_price_uses_avg_cost` and add a test that a startup poll failure writes no snapshot row.

## Warnings

### WR-01: Post-commit snapshot failure turns an executed trade into HTTP 500, and a client retry double-executes

**File:** `C:/!Data/260720_CURSOR/projects/finally/backend/app/services/portfolio.py:43-52`
**Issue:** `execute_trade` commits the trade in `db.write()`, runs `sync_tracked` in `finally`, then calls `await record_snapshot(db, cache)` outside any try block. If the snapshot insert fails, the exception propagates. The trade is already committed, but the client gets a 500. The trades API has no idempotency key (test A9 confirms repeated identical requests each execute), so a retry buys again. The snapshot write also needlessly takes a second lock acquisition and a second transaction for something the spec says is recorded "immediately after each trade execution".
**Fix:** Insert the snapshot in the same transaction as the trade, so both commit or neither does:

```python
async with db.write() as conn:
    (apply_buy if side == "buy" else apply_sell)(conn, ticker, quantity, price)
    trade = insert_trade(conn, ticker, side, quantity, price)
    insert_snapshot(conn, cache)
```

Move the `INSERT` out of `record_snapshot` into `insert_snapshot(conn, cache)` and call it from both places. `total_unrounded` already accepts a fetch callable, so it works with `conn` inside the block.

### WR-02: Unhandled exceptions bypass the error contract

**File:** `C:/!Data/260720_CURSOR/projects/finally/backend/app/errors.py:47-51`; `C:/!Data/260720_CURSOR/projects/finally/backend/app/services/pricing.py:18-22`
**Issue:** `register_handlers` covers `AppError`, `RequestValidationError` and `StarletteHTTPException`. Any other exception (for example a `massive` SDK error type other than `BadResponse`, a `urllib3` error that is not `HTTPError`, or a SQLite error) reaches Starlette's default handler and returns a plain-text `Internal Server Error` body. That violates the stated contract that "every error body is `{"error": ..., "detail": ...}`". `ensure_price` also catches only two exception types, so anything else from the Massive call becomes an uncontrolled 500.
**Fix:** Register a catch-all that logs the traceback and returns the contract body, without leaking internals:

```python
async def unexpected_error_handler(request, exc: Exception) -> JSONResponse:
    """Log an unexpected failure and render the contract body."""
    logger.exception("unhandled error", exc_info=exc)
    return JSONResponse({"error": "internal_error", "detail": "unexpected server error"}, 500)

# in register_handlers
app.add_exception_handler(Exception, unexpected_error_handler)
```

### WR-03: A zero fill price is accepted, and the position math then divides by zero

**File:** `C:/!Data/260720_CURSOR/projects/finally/backend/app/services/portfolio.py:45-47` (check), `:135` (division)
**Issue:** `execute_trade` rejects only `price is None`. A cached price of `0.0` (possible if a source publishes 0.00) fills a buy at zero cost, so `avg_cost = 0`. From then on `value_position` evaluates `(price - row["avg_cost"]) / row["avg_cost"]` and raises `ZeroDivisionError`, so `GET /api/portfolio` returns 500 until that position is fully sold. The same `0.0` is treated as missing by `value_position`'s `or` fallback, so the two code paths disagree on what a zero price means.
**Fix:** Treat a non-positive price as unavailable at fill time, and keep the valuation invariant that `avg_cost > 0`:

```python
if not price or price <= 0:
    raise AppError("market_unavailable", f"no price for {ticker}, retry")
```

Check existing rows for `avg_cost <= 0` in a migration or startup check if the risk is real for stored data.

### WR-04: Sub-cent overdraft tolerance can leave a negative cash balance, and cash is never rounded to cents

**File:** `C:/!Data/260720_CURSOR/projects/finally/backend/app/services/portfolio.py:61` (`cost > cash + EPSILON`), `:66-68` (debit), `:92-93` (credit)
**Issue:** `cost = quantity * price` carries up to 6 decimal places (4-dp quantity times 2-dp price). The buy check accepts a cost up to `EPSILON = 1e-6` above available cash, then stores `cash - cost`, which can be about `-0.000001`. The balance is persisted negative and no later buy can recover it without a sell. Cash is also written at full binary precision with no cent rounding. The spec does not say how cash precision works, so the rule itself needs to be decided.
**Fix:** Pick one money rule and apply it on both debit and credit. For example, round the cost to cents and compare cent values with no epsilon:

```python
cost = round(quantity * price, 2)
if cost > round(cash, 2):
    raise AppError(...)
conn.execute("UPDATE users_profile SET cash_balance = ? WHERE id = ?", (round(cash - cost, 2), DEFAULT_USER))
```

Apply the same rounding to the sell credit. Add a test that a buy whose cost exceeds cash by a sub-cent amount is rejected and that stored cash never goes negative.

### WR-05: `sync_tracked` runs outside the write lock, and the concurrency guarantee depends on an unstated invariant

**File:** `C:/!Data/260720_CURSOR/projects/finally/backend/app/services/portfolio.py:42-51`; `C:/!Data/260720_CURSOR/projects/finally/backend/app/services/tracking.py:18-25`
**Issue:** `ensure_price` (which may add a ticker to the source) runs before the write lock, and `sync_tracked` (which may remove any tracked ticker that is not yet committed to the watchlist or positions) runs after the lock is released. If another trade's `sync_tracked` runs between this trade's `ensure_price` and its write, the ticker is removed from the cache, and `cache.get_price` returns `None`, so a valid trade fails with `market_unavailable`. This cannot happen today. The trade path has no suspension point between the source add and the write, and the lock is never contended, so `ensure_price` and the write run without yielding. The protection therefore depends on the absence of `await` inside `db.write()` and in that window. A future change (a Massive call inside the window, for example) reopens the race silently.
**Fix:** Make the guarantee explicit rather than incidental. Hold one `asyncio.Lock` across `ensure_price`, the write and `sync_tracked`, or move `sync_tracked` inside the `db.write()` block so wanted and tracked are compared under the same lock. Document the invariant in `execute_trade`'s docstring either way.

### WR-06: The overspend concurrency test cannot fail if the lock is removed

**File:** `C:/!Data/260720_CURSOR/projects/finally/backend/tests/services/test_portfolio.py:193-205`
**Issue:** The test is named and documented as "Behaviour test: exactly one of two buys that need all cash fills", and the planning docs cite it as the overspend guard. The two trades run under `asyncio.gather`, but for an already-cached ticker `ensure_price` returns without suspending, and the write block has no `await`. Each trade therefore runs to completion before the other starts. The test passes with or without `db.write()`'s lock, so it provides no evidence of serialisation, and no test in the suite exercises lock contention at all.
**Fix:** Either add a test that actually contends the lock (for example, a fake `source.validate_ticker` that suspends and an uncached ticker, so both trades reach the write at the same time), or rename the test to what it checks and state that the overspend guard relies on synchronous read-and-write. Confirm the test fails when the `read cash / write cash` pair is split by an `await`.

## Info

### IN-01: `get_portfolio` re-reads cash and positions and recomputes the valuation

**File:** `C:/!Data/260720_CURSOR/projects/finally/backend/app/services/portfolio.py:146-157` and `:139-143`
**Issue:** `get_portfolio` fetches positions and cash, then `total_unrounded` fetches both again and values every position a second time. The duplicate read is harmless today only because the function is synchronous.
**Fix:** `total = cash + sum(p["market_value"] for p in positions)`, using the lists already built.

### IN-02: Truthiness test on `sqlite3.Row`

**File:** `C:/!Data/260720_CURSOR/projects/finally/backend/app/services/portfolio.py:69`, `:87`
**Issue:** `if pos:` works only because a `Row` has a length equal to its column count. It reads as a None check but is not one.
**Fix:** `if pos is not None:`.

### IN-03: Magic numbers repeated across the module

**File:** `C:/!Data/260720_CURSOR/projects/finally/backend/app/services/portfolio.py:20`, `:24-26`, `:70`, `:90`, `:151`, `:153-155`, `:165`
**Issue:** The 4-dp quantity precision appears as `round(..., 4)` three times and the 2-dp money precision in several places. `24` (hours) is inline in `get_history`.
**Fix:** Name them, for example `QUANTITY_DP = 4`, `MONEY_DP = 2`, `HISTORY_HOURS = 24`.

### IN-04: `services/portfolio.py` mixes four concerns in 183 lines

**File:** `C:/!Data/260720_CURSOR/projects/finally/backend/app/services/portfolio.py`
**Issue:** Trade execution, position math, valuation, history and snapshot writes share one module. The project guidance asks for short modules and functions.
**Fix:** Split into `trading.py` (execute, apply, insert) and `valuation.py` (value, total, get_portfolio, get_history, snapshot).

### IN-05: The service layer imports the Massive SDK exception types

**File:** `C:/!Data/260720_CURSOR/projects/finally/backend/app/services/pricing.py:5-6`
**Issue:** `ensure_price` depends on `massive.exceptions.BadResponse` and `urllib3.exceptions.HTTPError`, so a provider change leaks into the trade service and the simulator path cannot raise these at all.
**Fix:** Have the market package translate provider failures into one domain exception, and catch only that here.

### IN-06: Side is typed `str` at the boundary and validated later

**File:** `C:/!Data/260720_CURSOR/projects/finally/backend/app/routes/portfolio.py:16`
**Issue:** `side: str` lets any string reach the service, where `SIDES` rejects it with `invalid_request`. Typing the field as a literal rejects it at the boundary with the same contract body.
**Fix:** `side: Literal["buy", "sell"]`. Keep the service check, since the LLM path calls the service directly.

### IN-07: Raw user input is echoed unbounded in error details

**File:** `C:/!Data/260720_CURSOR/projects/finally/backend/app/services/tickers.py:15` and `:24`
**Issue:** `f"'{raw}' is not a valid ticker"` and `f"'{raw}' is not a number"` echo the entire submitted value with no length cap. This is not an injection path (the body is JSON), but a very large value is returned in full.
**Fix:** Truncate the echoed value, for example `raw[:20]`, or omit it.

### IN-08: Snapshot table grows without bound

**File:** `C:/!Data/260720_CURSOR/projects/finally/backend/app/services/snapshots.py:10`, `:13-20`
**Issue:** A snapshot every 30 seconds is about 2,880 rows per day, and nothing prunes them. The endpoint filters to 24 hours, so the table keeps growing with rows that are never read.
**Fix:** Delete rows older than 24 hours in the snapshot loop, or document that retention is intentionally unlimited.

### IN-09: The `finally` sync can replace the trade's own exception

**File:** `C:/!Data/260720_CURSOR/projects/finally/backend/app/services/portfolio.py:50-51`
**Issue:** If `sync_tracked` raises while an `AppError` (for example `insufficient_cash`) is propagating, the sync's exception replaces it. A 400 becomes a 500.
**Fix:** Keep the sync out of `finally` and call it on both paths explicitly, or log and suppress sync failures so they cannot mask the trade result.

### IN-10: Duplicated test helpers and an identity test that proves nothing about behaviour

**File:** `C:/!Data/260720_CURSOR/projects/finally/backend/tests/api/test_portfolio_api.py:12-17`, `:39-40`; `C:/!Data/260720_CURSOR/projects/finally/backend/tests/services/test_portfolio.py:16-17`
**Issue:** `snapshot_count`, `cash` and `position` are redefined in several files. `rows()` is a one-line wrapper around `db.query`. `test_route_calls_shared_execute_trade` asserts an object identity and does not check behaviour.
**Fix:** Move the helpers into a shared `tests/helpers.py` or the conftest, delete the wrapper, and replace the identity test with a behavioural check (the route and a direct service call produce the same row).

---

**Necessity:** No necessity findings. The guards reviewed (`normalize_quantity`'s `TypeError`/`ValueError` handling, `normalize_ticker`'s `raw or ""`, `Database.rollback`'s `in_transaction` check, the broad `except` in `snapshot_loop`) all sit on trust-boundary data (HTTP body, future LLM output) or are required by sqlite's auto-rollback behaviour, so they are not necessity candidates.

---

_Reviewed: 2026-11-19T00:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
