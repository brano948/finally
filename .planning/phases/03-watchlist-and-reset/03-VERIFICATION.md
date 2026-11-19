---
phase: 03-watchlist-and-reset
verified: 2026-11-19T16:20:00Z
status: human_needed
score: 21/21 must-haves verified
covered_files:
  - .planning/phases/03-watchlist-and-reset/03-01-PLAN.md
  - .planning/phases/03-watchlist-and-reset/03-01-SUMMARY.md
  - .planning/phases/03-watchlist-and-reset/03-02-PLAN.md
  - .planning/phases/03-watchlist-and-reset/03-02-SUMMARY.md
  - backend/app/main.py
  - backend/app/routes/portfolio.py
  - backend/app/routes/watchlist.py
  - backend/app/services/reset.py
  - backend/app/services/watchlist.py
  - backend/tests/api/test_reset_api.py
  - backend/tests/api/test_watchlist_api.py
  - backend/tests/services/test_reset.py
  - backend/tests/services/test_watchlist.py
covered_digest: "v4:sha256:ec4965c67bc55698e358d6000e46531f50db9454fa7729df6c9f42025dc5ee32"
behavior_unverified: 0
overrides_applied: 0
gaps: []
human_verification:
  - test: "Live uvicorn smoke (03-02 Task 3 human-check). Set DB_PATH to a file under a temporary directory, run `uv run uvicorn app.main:app --port 8000` from backend/. In a second shell: POST /api/watchlist {ticker: PYPL}, POST /api/portfolio/trade {AAPL, 1, buy}, POST /api/portfolio/reset, GET /api/portfolio, GET /api/watchlist. Press Ctrl+C in the server shell."
    expected: "Reset returns 200 with cash_balance 10000.0; GET /api/portfolio shows cash_balance 10000.0 and no positions; GET /api/watchlist lists the ten defaults (no PYPL); server log ends with 'Application shutdown complete' and contains no traceback."
    why_human: "The in-process TestClient does not exercise the real uvicorn process, real HTTP or its shutdown sequence. Not run by the executor (workflow.human_verify_mode = end-of-phase)."
advisory_warnings:
  - id: WR-01
    summary: "GET /api/watchlist is a sync def route, so it runs on a worker thread and uses the shared reader sqlite3 connection that every other reader uses from the event-loop thread"
  - id: WR-02
    summary: "After reset on the Massive source, restored default tickers have price null until the next poll (MassiveDataSource.add_ticker does not seed the cache; untested because all tests use FrozenSource)"
  - id: WR-03
    summary: "Unauthenticated body-less POST /api/portfolio/reset is cross-site triggerable; this is the accepted risk AR-03-02 / T-03-10, no CORS middleware is installed"
---

# Phase 3: Watchlist and Reset Verification Report

**Phase Goal:** A user can manage the watchlist, with prices tracked correctly, and reset the account to its starting state in one call
**Verified:** 2026-11-19T16:20:00Z
**Status:** human_needed
**Re-verification:** No - initial verification

## Goal Achievement

All four ROADMAP success criteria are met in the code, and the full test suite and ruff are green on re-run. Status is `human_needed` only because the live uvicorn smoke test in 03-02 Task 3 has not been run. There are no gaps. Three review warnings are open (see Advisory section); none contradicts a success criterion.

### Observable Truths

ROADMAP success criteria (the contract):

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| SC1 | `GET /api/watchlist` lists the ten default tickers, each with latest price and daily change % | VERIFIED | `services/watchlist.py:40-43` reads `LIST_SQL` (`ORDER BY added_at, rowid`) and joins `cache.get()` into entries with `price`, `previous_price`, `daily_change_percent`, `direction`, `timestamp` (`_entry`, :22-27). Route `routes/watchlist.py:17-20`, registered in `main.py:52`. Tests: `test_list_order_is_seed_order`, `test_list_reports_daily_change` (110 vs baseline 100 gives 10.0), `test_get_lists_ten_defaults_with_price_and_daily_change` (HTTP, all ten priced 100.0). |
| SC2 | POST adds a valid ticker (then it has a price); repeat add 400 `duplicate_watchlist`; malformed 400 `invalid_ticker`; DELETE removes or 400 `not_in_watchlist`; add/remove each go through one reusable service function | VERIFIED | `add_ticker`/`remove_ticker` (`watchlist.py:50-86`). `normalize_ticker` (`tickers.py:11-16`) raises `invalid_ticker`; `STATUS` maps `duplicate_watchlist` and `not_in_watchlist` to 400 (`errors.py:18-19`). Routes are thin calls into the service (`routes/watchlist.py:23-34`). Tests: `test_post_adds_ticker_then_get_lists_it`, `test_post_duplicate_returns_400_duplicate_watchlist`, `test_post_malformed_returns_400_invalid_ticker`, `test_delete_absent_returns_400_not_in_watchlist`, `test_delete_malformed_returns_400_invalid_ticker`, `test_delete_removes_ticker_and_get_omits_it`. `test_route_calls_shared_service` asserts the route and service are the same function objects. |
| SC3 | After removing a watchlist ticker that holds a position, the position remains and `GET /api/portfolio` still shows a live price; removing an unheld ticker stops tracking, price leaves the cache | VERIFIED | `sync_tracked` (`tracking.py:18-25`) computes wanted = watchlist UNION positions, so a held ticker stays tracked; an unheld one goes through `source.remove_ticker`, which evicts the cache entry (interface contract `interface.py:39-40`; Simulator `simulator.py:255-257`, Massive `massive_client.py:129-132`). `remove_ticker` calls `sync_tracked` in a `finally` after the write block (`watchlist.py:84-85`). Tests: `test_remove_keeps_held_ticker_tracked`, `test_remove_untracks_ticker_without_position` (asserts `cache.get("GOOGL") is None`), HTTP `test_held_ticker_keeps_price_after_delete` (portfolio `current_price == 100.0`). |
| SC4 | With trades, an extra watchlist ticker and a directly inserted `chat_messages` row, `POST /api/portfolio/reset` returns cash to $10,000 with no positions, trades, snapshots or chat, and the watchlist is exactly the ten defaults with tracking matching | VERIFIED | `reset_portfolio` (`reset.py:15-28`): one `db.write()` block deletes `CLEARED = (positions, trades, portfolio_snapshots, chat_messages, watchlist)` scoped by `user_id`, sets cash to `STARTING_CASH`, re-seeds via `db.seed_watchlist()`, then `sync_tracked` in `finally`. Route `portfolio.py:41-45`. Tests: `test_reset_clears_state_over_http` (trade, PYPL, directly-inserted chat row, snapshot count >= 1, then all four tables empty, cash 10000.0), `test_reset_restores_watchlist_and_tracking_over_http`, `test_reset_end_to_end_over_http`, service `test_reset_restores_watchlist_and_tracking` (PYPL held then gone from cache, GOOGL re-tracked and priced). |

Plan 03-01 truths (all verified by code read plus named tests): ordering by seed order with `rowid` tiebreak (`test_list_order_is_seed_order`); null in the five value keys when uncached (`test_list_price_null_when_uncached`); POST returns 200 `{ticker}` and tracks the ticker; duplicate rejected whether or not cached, without a provider call (early `_listed` check before `ensure_price`, `watchlist.py:53-54`, `test_add_duplicate_uncached_returns_duplicate_before_provider`); malformed ticker on POST and DELETE returns 400 with the path segment normalised (`remove_ticker` calls `normalize_ticker`); failed add leaves the new ticker untracked (`finally` re-sync, `test_failed_add_untracks_new_ticker`); 502 `market_unavailable` without upstream text (`pricing.py:20-22`, `test_post_massive_error_returns_502_without_upstream_text`); shared service objects (`test_route_calls_shared_service`).

Plan 03-02 truths: reset returns 200 `{cash_balance: 10000.0}`; all four tables cleared and cash restored; rollback on seed failure leaves every table and the tracked set consistent (`test_reset_rolls_back_when_seed_fails`); no snapshot recorded (`test_reset_clears_snapshots_without_recording_one`, `test_reset_history_is_empty_after_reset`); route and service share `reset_portfolio` (`test_reset_route_calls_shared_service`); GET on the reset path returns 405 with the error envelope (`test_reset_route_is_post_only_with_error_envelope`, handler `errors.py:45-48`); idempotent second reset (`test_second_reset_is_idempotent`).

**Score:** 21/21 truths verified (4 roadmap criteria + 17 distinct plan-level truths); 0 present-but-behavior-unverified.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `backend/app/services/watchlist.py` | `list_watchlist`, `add_ticker`, `remove_ticker` | VERIFIED | 86 lines, real SQL, parameterised, imported by route and tests |
| `backend/app/routes/watchlist.py` | GET/POST/DELETE under `/api/watchlist` | VERIFIED | Thin handlers; router included at `main.py:52` |
| `backend/app/services/reset.py` | `reset_portfolio`, `CLEARED` | VERIFIED | One write block plus `finally` re-sync |
| `backend/app/routes/portfolio.py` | `POST /reset` | VERIFIED | `post_reset` calls the shared service |
| `backend/app/main.py` | watchlist router include | VERIFIED | Diff vs phase base is exactly the import line and one `include_router` line (lifespan untouched) |
| Four test modules | Service and API contract tests | VERIFIED | 13 + 6 + 12 + 8 tests, 41 passed when run together |

### Key Link Verification

| From | To | Via | Status |
|------|----|-----|--------|
| `routes/watchlist.py` | `services/watchlist.py` | named imports, called with `state.db/cache/source` | WIRED |
| `routes/portfolio.py` | `services/reset.py` | `reset_portfolio(state.db, state.source)` | WIRED |
| `services/reset.py` | `db/database.py` | `db.write()` block, `db.seed_watchlist()` on the same connection (`write()` yields `self.conn`) | WIRED |
| `services/reset.py`, `services/watchlist.py` | `services/tracking.py` | `await sync_tracked(db, source)` in `finally` after the write block | WIRED |
| `main.py` | `routes/watchlist.py` | `app.include_router(watchlist.router)` | WIRED |

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|----------|------|--------|-----------|--------|
| `list_watchlist` | ticker list and prices | SQLite `watchlist` via `db.query`, `PriceCache.get` | Yes (DB rows plus live cache) | FLOWING |
| `reset_portfolio` | deleted rows, cash, seed | real DELETE/UPDATE/INSERT on the write connection | Yes | FLOWING |
| `GET /api/portfolio` after DELETE | `current_price` of held ticker | cache entry kept by `sync_tracked` | Yes (asserted 100.0 over HTTP) | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command (from backend/) | Result | Status |
|----------|-------------------------|--------|--------|
| Phase 3 tests | `uv run --extra dev pytest -q tests/services/test_watchlist.py tests/services/test_reset.py tests/api/test_watchlist_api.py tests/api/test_reset_api.py` | 41 passed | PASS |
| Full suite (3 re-runs) | `uv run --extra dev pytest -q` | run 1: 336 passed, 1 failed (flaky `test_valuation`); run 2: 337 passed; run 3: 337 passed; earlier run: 336 passed, 1 failed (same flaky test) | PASS (the only failure is the known flake) |
| Lint | `uv run --extra dev ruff check app/ tests/` | All checks passed | PASS |
| Flake is independent of phase 3 | `pytest tests/services/test_valuation.py::test_latest_snapshot_matches_valuation` x15 in isolation | 11 passed, 4 failed | Confirms pre-existing, not a phase 3 regression |

The flaky test: `git diff 1bb0fe7 HEAD` shows no change to `test_valuation.py`, `services/portfolio.py`, `services/snapshots.py` or `app/market`. It fails in isolation about 4 in 15 runs, with the failing value being an earlier snapshot (10200.0 against 9600.0 expected). The query orders by `recorded_at DESC` with no tiebreak, consistent with the deferred-items hypothesis, but the root cause is still unproven. Tracked in `deferred-items.md`; not counted against this phase.

### Probe Execution

SKIPPED. The plans declare no probe scripts and no `scripts/*/tests/probe-*.sh` apply to this phase.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| WATCH-01 | 03-01 | GET watchlist with price and daily change % | SATISFIED | SC1 evidence |
| WATCH-02 | 03-01 | POST validates ticker and adds it | SATISFIED | `add_ticker` plus `ensure_price`; malformed 400, unknown 404, market error 502 tests |
| WATCH-03 | 03-01 | Duplicate add returns 400 `duplicate_watchlist` | SATISFIED | early check and in-lock re-check; HTTP test |
| WATCH-04 | 03-01 | DELETE removes; absent gives 400 `not_in_watchlist` | SATISFIED | `remove_ticker`; HTTP tests |
| WATCH-05 | 03-01 | Held ticker keeps position and price after removal | SATISFIED | SC3 evidence |
| WATCH-06 | 03-01 | Unheld removed ticker leaves the cache | SATISFIED | SC3 evidence |
| WATCH-07 | 03-01 | REST and LLM share one watchlist service function | SATISFIED for Phase 3 scope: REST uses the same functions the chat flow will import; the identity test pins the route-to-service link. The chat caller itself lands in Phase 6. |
| RESET-01 | 03-02 | Reset sets cash to 10000.0 and deletes positions, trades, snapshots | SATISFIED | `reset.py`; service and HTTP tests |
| RESET-02 | 03-02 | Reset restores the ten defaults and updates tracking | SATISFIED | `reset.py` plus `sync_tracked`; `test_reset_restores_watchlist_and_tracking` (service and HTTP) |
| CHAT-08 | 03-02 | Reset clears chat history | SATISFIED | `chat_messages` in `CLEARED`; `test_reset_clears_chat_history`, `test_reset_clears_state_over_http` |

Orphaned requirements: none. All ten IDs mapped to Phase 3 in REQUIREMENTS.md are claimed by a plan.

### Plan Prohibitions

`must_haves.prohibitions` in both plans are plain-string items with no tier descriptor. They were checked directly against the code, so none is left unverified.

| Prohibition | Result |
|-------------|--------|
| No changes to `app/market`, `tests/market`, `test_health.py`, `pyproject.toml`, `uv.lock` | Confirmed: `git diff --stat 1bb0fe7 HEAD` on those paths is empty |
| `main.py` changes limited to import and one `include_router` line | Confirmed by diff |
| No `sync_tracked` or `await` inside a `db.write()` block | Confirmed in `watchlist.py` and `reset.py` (all re-syncs are in `finally` after the block) |
| No Massive exception text in a response body | Confirmed: fixed 502 detail, upstream text logged only (`pricing.py:21-22`); HTTP test |
| No snapshot recorded by reset | Confirmed: no `insert_snapshot` call in `reset.py`; two tests |
| Table names only from the `CLEARED` constant | Confirmed: `reset.py:12,19-20`, user id bound as `?` |
| No chat row left for the default user | Confirmed (`chat_messages` is in `CLEARED`) |
| Only rows for `DEFAULT_USER` deleted | Confirmed: every DELETE is `WHERE user_id = ?` |
| No `prior-impl/` references, no `.env` reads | Confirmed: grep over `app` and `tests` finds none |
| Do not stop streaming a held ticker | Confirmed (SC3) |

### Anti-Patterns Found

None blocking. A scan of the nine phase 3 source and test files for `TBD|FIXME|XXX|TODO|HACK|PLACEHOLDER` found no markers. No stubs: every handler reaches real SQL and the cache.

### Review Warnings Weighed Against the Success Criteria

None of WR-01..03 makes a roadmap success criterion fail, so none is treated as a gap. All three are open (disposition `open`) and should be triaged before or during Phase 4.

- **WR-01 (sync `def` GET route on the shared reader connection), advisory with a real follow-on cost.** Confirmed in `routes/watchlist.py:17-18`: it is the only sync route, and the other readers run on the event-loop thread. SC1 is functionally satisfied and every test passes. It is a latent thread-safety inconsistency on `Database.reader` (opened with `check_same_thread=False`), not a demonstrated failure. It matters more once Phase 4's SSE stream and Phase 5's polling frontend call this route concurrently with the other readers. The fix is one word (`async def`). Recommend fixing it as a small follow-up.
- **WR-02 (null price after reset on the Massive source), advisory.** Confirmed: `MassiveDataSource.add_ticker` (`massive_client.py:125-127`) only appends to the ticker list and does not write the cache. A default ticker removed earlier and restored by reset has `price: null` until the next poll, up to 15 s on the free tier. SC4 requires the watchlist to be the ten defaults "with price tracking matching". Tracking does match (the source tracks exactly the wanted set), and prices arrive on the next poll, so the criterion holds. The simulator, the default source, seeds immediately and is unaffected. This path is untested because every test uses `FrozenSource`. It is a Massive-only, bounded-duration degradation, not a goal failure.
- **WR-03 (cross-site reset), accepted risk.** Matches `T-03-10` / `AR-03-02` in 03-SECURITY.md (single-user local app, no login by design). No CORS middleware is installed. Not a verification gap. Revisit only if the port is exposed beyond localhost.

Info items IN-01..05 are cosmetic or test hygiene; none affects goal achievement. IN-02 (history is empty for up to 30 s after reset) is a deliberate assumption (A3), pinned by tests, but Phase 5/7 should expect it when asserting that the P&L chart has data points after a reset.

Security audit (03-SECURITY.md): 12 of 12 threats closed, 0 open. Its non-blocking note on T-03-04 is that the in-lock duplicate re-check is not reached by any test, so under a true concurrent race the loser could get 500 `internal_error` rather than 400. The DB UNIQUE constraint prevents a duplicate row, so there is no data corruption.

### Human Verification Required

#### 1. Live uvicorn smoke test (03-02 Task 3 human-check)

**Test:** Set `DB_PATH` to a file under a temporary directory. From `backend/`, run `uv run uvicorn app.main:app --port 8000`. In a second shell: POST `/api/watchlist` with `{"ticker":"PYPL"}`, POST `/api/portfolio/trade` with AAPL, quantity 1, side buy, then POST `/api/portfolio/reset`, then GET `/api/portfolio` and GET `/api/watchlist`. Press Ctrl+C in the server shell.
**Expected:** Reset returns 200 with `cash_balance` 10000.0. `GET /api/portfolio` shows cash 10000.0 and no positions. `GET /api/watchlist` lists the ten defaults and no PYPL. The server log ends with `Application shutdown complete` and has no traceback.
**Why human:** The in-process TestClient does not exercise the real server process, real HTTP or its shutdown sequence. The executor deferred it to this verifier under `workflow.human_verify_mode = end-of-phase`.

Optional (VALIDATION.md): with a real `MASSIVE_API_KEY`, POST an uncached ticker and confirm 200, with `price` null in `GET /api/watchlist` until the next poll. This also shows WR-02's behaviour live.

### Gaps Summary

No gaps. All four roadmap success criteria and all plan-level truths are met by real, wired, tested code. The suite is green (337 passed, ruff clean) apart from the pre-existing intermittent `test_latest_snapshot_matches_valuation`, which this phase did not touch and which fails about 4 in 15 runs in isolation. The only outstanding item is the manual live smoke test. WR-01 is a cheap fix worth doing before Phase 4 adds concurrent readers.

---

_Verified: 2026-11-19T16:20:00Z_
_Verifier: Claude (gsd-verifier)_
