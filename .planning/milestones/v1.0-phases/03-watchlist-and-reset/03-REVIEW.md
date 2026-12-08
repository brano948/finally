---
phase: 03-watchlist-and-reset
reviewed: 2026-11-19T00:00:00Z
depth: standard
files_reviewed: 9
files_reviewed_list:
  - backend/app/main.py
  - backend/app/routes/portfolio.py
  - backend/app/routes/watchlist.py
  - backend/app/services/reset.py
  - backend/app/services/watchlist.py
  - backend/tests/api/test_reset_api.py
  - backend/tests/api/test_watchlist_api.py
  - backend/tests/services/test_reset.py
  - backend/tests/services/test_watchlist.py
findings:
  critical: 0
  warning: 3
  info: 5
  total: 8
  necessity: 1
status: issues_found
---

# Phase 3: Code Review Report

**Reviewed:** 2026-11-19
**Depth:** standard
**Files Reviewed:** 9
**Status:** issues_found

## Summary

Reviewed the watchlist and reset services, their routes, lifespan wiring and the four test modules. I also read the collaborators they depend on (`db/database.py`, `services/tracking.py`, `services/pricing.py`, `services/tickers.py`, `market/simulator.py`, `market/massive_client.py`, `errors.py`) to trace behaviour across the boundary.

The core logic holds up. Each `db.write()` block has no `await` and reads through the yielded connection. `sync_tracked` has no real suspension point, so the tracked set cannot be torn between a read and its apply. The duplicate re-check inside the write block correctly covers the window left by the Massive `to_thread` validation. Rollback and re-sync are covered by tests.

Defects found:
- A thread-safety inconsistency in the GET watchlist route.
- A missing price after reset on the Massive source.
- An unauthenticated, body-less destructive endpoint that a cross-site page can trigger.
- Several low-value tests.

No Critical issues.

## Warnings

### WR-01: `GET /api/watchlist` is a sync `def`, so it uses the shared reader connection from a worker thread

**File:** `backend/app/routes/watchlist.py:17-20`
**Issue:** `get_watchlist` is declared `def`, so FastAPI runs it in the threadpool. It calls `list_watchlist`, which calls `db.query` on `Database.reader`. Every other reader of that connection (`get_portfolio`, `get_history`, `wanted_tickers` via `sync_tracked`, the snapshot loop) runs on the event-loop thread, because those routes are `async def`. The design (one `reader` connection, `check_same_thread=False`) assumes a single thread uses it. Now a worker thread and the loop thread can execute on the same `sqlite3.Connection` at the same time, for example a watchlist poll concurrent with a portfolio poll or a trade's `sync_tracked`. This depends on SQLite's serialized mode being compiled in, and Python's sqlite3 layer adds no protection of its own. The failure is intermittent and hard to reproduce. The other four routes in this phase are `async def`, so the sync `def` is an unexplained outlier.
**Fix:**
```python
@router.get("")
async def get_watchlist(request: Request) -> list[dict]:
    """Watchlist tickers with their latest prices."""
    return list_watchlist(request.app.state.db, request.app.state.cache)
```

### WR-02: After reset on the Massive source, restored watchlist tickers have no price until the next poll

**File:** `backend/app/services/reset.py:25-27` (cause in `backend/app/market/massive_client.py:125-127`)
**Issue:** `reset_portfolio` re-seeds the ten default tickers and calls `sync_tracked`, which calls `source.add_ticker` for any default ticker the source no longer tracks. `SimulatorDataSource.add_ticker` seeds the cache immediately. `MassiveDataSource.add_ticker` only appends to its list and writes nothing to the cache.

Scenario: the user removed GOOGL earlier, so `remove_ticker` evicted its cache entry, then calls reset. `GET /api/watchlist` then returns `price: null` for GOOGL for up to one poll interval (15 s on the free tier). The SSE stream omits it, the heatmap and header can miss it, and a trade has to go through `ensure_price` validation, which costs a rate-limited API call.

All tests use `FrozenSource`, which seeds on add, so this path is untested. `add_ticker` in the watchlist service avoids the problem only because `ensure_price` validates first. Reset has no equivalent step.
**Fix:** Have `sync_tracked` (or reset) call `ensure_price` for wanted tickers that are not in the cache, instead of relying on `source.add_ticker` to seed prices. Alternatively, trigger one immediate poll from `MassiveDataSource.add_ticker`. Add a test with a source whose `add_ticker` does not seed the cache.

### WR-03: Unauthenticated, body-less destructive endpoint is triggerable cross-site

**File:** `backend/app/routes/portfolio.py:41-45`
**Issue:** `POST /api/portfolio/reset` takes no body and no auth. A page on any origin the user visits can send it with `fetch("http://localhost:8000/api/portfolio/reset", {method: "POST", mode: "no-cors"})`. A body-less POST is a CORS simple request, so no preflight blocks it. DNS rebinding also reaches it. It wipes positions, trades, snapshots and chat history. The plan says "no login" by design and the data is simulated, so this is a deliberate trade-off. But this is the one endpoint where drive-by data loss is trivial, and a cheap guard exists.
**Fix:** Reject cross-origin mutations with a small check. A minimal option is a dependency on the mutating routers:
```python
async def same_origin(request: Request) -> None:
    origin = request.headers.get("origin")
    if origin and origin != f"{request.url.scheme}://{request.headers['host']}":
        raise AppError("invalid_request", "cross-origin request rejected")
```
Wire it with `dependencies=[Depends(same_origin)]` on the reset route (ideally on all mutating routes). If this is accepted as out of scope, record it in the plan's threat model.

## Info

### IN-01: `remove_ticker` takes a `cache` argument it never uses

**File:** `backend/app/services/watchlist.py:69-76`
**Category:** necessity
**Issue:** `cache` is never referenced in the body of `remove_ticker`, which is the evidence that nothing needs it. The docstring says it is kept "so the call shape is the same as add_ticker". That is generality without an instantiation: `sync_tracked` already evicts the cache entry through `source.remove_ticker`. The parameter forces the route to pass `state.cache` and the tests to pass an unused argument at six call sites.
**Fix:** Drop the parameter (`remove_ticker(db, source, raw)`) and update the route and tests. Keep it only if the chat flow genuinely needs a uniform signature, and say so in the docstring.

### IN-02: After reset the P&L history stays empty until the next 30 s tick

**File:** `backend/app/services/reset.py:15-28`
**Issue:** The snapshot loop records a row at startup and then every 30 s. Reset deletes all snapshots and records none (asserted by `test_reset_clears_snapshots_without_recording_one`). After a reset the P&L chart has no data points for up to 30 s, while a fresh start has one immediately. The plan gives the chart a $10,000 baseline, and the E2E scenario "reset then P&L chart has data points" can flake on this gap.
**Fix:** Insert one snapshot at the starting cash inside the reset write block, for example by calling `insert_snapshot(conn, cache)` (this needs `cache` passed in). Or document the gap and have the frontend draw the baseline.

### IN-03: `reset_portfolio` writes through `db.conn` implicitly, bypassing the yielded `conn`

**File:** `backend/app/services/reset.py:25`
**Issue:** The block uses `conn` for the DELETEs and UPDATE but calls `db.seed_watchlist()`, which writes through `self.conn`. It is correct only because `write()` yields `db.conn`. The module's own rule ("every read goes through the yielded conn") is bypassed by a hidden identity. If `write()` ever yields a different connection, the seed would run outside the transaction without any error.
**Fix:** Give `seed_watchlist` an optional `conn` parameter, or have reset insert the defaults through the `conn` it holds.

### IN-04: Lifespan shutdown skips `db.close()` if `source.stop()` raises

**File:** `backend/app/main.py:42-43`
**Issue:** `await app.state.source.stop()` and `db.close()` run in sequence inside one `finally`. An exception from `stop()` leaves both SQLite connections open. This is minor, but it is a cheap hardening of cleanup order.
**Fix:**
```python
finally:
    ...
    try:
        await app.state.source.stop()
    finally:
        db.close()
```

### IN-05: Several tests are tautological or duplicated

**File:** `backend/tests/api/test_reset_api.py:9-23,35-38,101-102`; `backend/tests/api/test_watchlist_api.py:98-112`
**Issue:**
- `test_reset_route_calls_shared_service` and `test_route_calls_shared_service` assert `routes.fn is service.fn`. This only checks that an import line exists and fails on harmless refactors such as an alias or wrapper.
- `test_watchlist_routes_registered` is redundant with the tests that already call all three routes.
- `test_reset_end_to_end_over_http` duplicates `test_reset_clears_state_over_http` and `test_reset_restores_watchlist_and_tracking_over_http`.
- `test_reset_returns_cash_balance_body` repeats the `{"cash_balance": 10000.0}` assertion in the first test and in `test_second_reset_is_idempotent`.
- The API `count` helper counts all rows without a `user_id` filter, unlike the service-test helper.
- `test_reset_clears_state_over_http` inserts the chat row through `db.conn.execute`, bypassing the write lock.

**Fix:** Delete the identity and registration tests and the duplicated end-to-end test. Insert the chat row through `await db.write()`, or an equivalent helper, as the service tests do.

---

_Reviewed: 2026-11-19_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
