---
phase: 02-portfolio-trading-and-snapshots
verified: 2026-11-19T09:45:00Z
status: gaps_found
score: 4/5 roadmap success criteria verified (SC4 and SC5 hold in normal operation; one accuracy gap, CR-01, is partial)
covered_files:
  - .planning/phases/02-portfolio-trading-and-snapshots/02-01-PLAN.md
  - .planning/phases/02-portfolio-trading-and-snapshots/02-01-SUMMARY.md
  - .planning/phases/02-portfolio-trading-and-snapshots/02-02-PLAN.md
  - .planning/phases/02-portfolio-trading-and-snapshots/02-02-SUMMARY.md
  - .planning/phases/02-portfolio-trading-and-snapshots/02-03-PLAN.md
  - .planning/phases/02-portfolio-trading-and-snapshots/02-03-SUMMARY.md
  - backend/app/errors.py
  - backend/app/main.py
  - backend/app/routes/portfolio.py
  - backend/app/services/portfolio.py
  - backend/app/services/pricing.py
  - backend/app/services/snapshots.py
  - backend/app/services/tickers.py
  - backend/app/services/tracking.py
covered_digest: "v4:sha256:14e19fa76f1aac4eab60fb8b85817f43110507b788a8af0628fd2a687a8fbb87"
behavior_unverified: 1
overrides_applied: 0
gaps:
  - truth: "A user can read an accurate portfolio and value history (roadmap goal; SC4 total value = cash + sum(quantity x price), SC5 snapshots)"
    status: partial
    reason: "CR-01 reproduced. A held position with no cached price is valued at avg_cost (portfolio.py value_position: `cache.get_price(...) or row['avg_cost']`). GET /api/portfolio then reports current_price = avg_cost with zero P&L as if it were a live quote, and record_snapshot persists cash + cost basis as total_value every 30 s. The state is reachable on the Massive path: MassiveDataSource.start() lets the app start with an empty cache when the first poll fails, and snapshot_loop records immediately. The behavior is deliberate (plan assumption A2, pinned by test_position_without_cached_price_uses_avg_cost), so the developer may choose to accept it with an override."
    artifacts:
      - path: "backend/app/services/portfolio.py"
        issue: "value_position falls back to avg_cost; record_snapshot persists the resulting total"
      - path: "backend/tests/services/test_valuation.py"
        issue: "test_position_without_cached_price_uses_avg_cost enshrines the fallback"
    missing:
      - "record_snapshot skips (and logs) when any held ticker has no cached price"
      - "value_position stops presenting avg_cost as a live price (None plus a flag, or market_unavailable on the read path)"
      - "Replace the fallback test and add a test that a failed startup poll writes no snapshot row"
human_verification:
  - test: "Run uvicorn from backend/, buy once with curl, GET /api/portfolio/history, then press Ctrl+C in the console"
    expected: "Log ends with 'Application shutdown complete' (or equivalent) and no traceback; no CancelledError noise"
    why_human: "Real SIGINT delivery on Windows cannot be sent from this agent. I ran the server, buy, portfolio, history and a 30 s tick successfully, but had to terminate the process with taskkill, so the real Ctrl+C path was not exercised. Shutdown ordering is covered by TestClient tests with an ordering spy only."
behavior_unverified_items:
  - truth: "Stopping the server while the snapshot task runs exits cleanly (SC5, FOUND-05) under a real uvicorn process"
    test: "Start uvicorn, make one trade, press Ctrl+C"
    expected: "Snapshot task cancelled and awaited, source stopped, database closed, no traceback"
    why_human: "Tests prove ordering through TestClient lifespan with spies; a real signal-driven shutdown is not exercised by any test"
---

# Phase 2: Portfolio, Trading and Snapshots Verification Report

**Phase Goal:** A user can buy and sell at the current price through the REST API and read an accurate portfolio and value history
**Verified:** 2026-11-19
**Status:** gaps_found
**Re-verification:** No, initial verification

## Goal Achievement

The trade path, error contract, portfolio read, history and snapshot task exist, are wired, and work against a real running uvicorn process. One accuracy defect (CR-01) is real and reproduced. It is reachable only when a held ticker has no cached price, which in practice means a Massive outage or startup poll failure. The five roadmap success criteria hold under normal operation.

### Observable Truths (ROADMAP success criteria, the contract)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Buy lowers cash by qty x cache price and creates a position; second buy at a different price gives weighted `avg_cost`; partial sell keeps `avg_cost`; full sell deletes the row | VERIFIED | `apply_buy` / `apply_sell` in `services/portfolio.py` read directly. Tests `test_weighted_average_on_second_buy`, `test_partial_sell_keeps_avg_cost`, `test_full_sell_deletes_position`, `test_buy_fills_at_cache_price_and_records_snapshot` pass. Live run: buy 1.23456 AAPL at 190.07 gave cash 9765.34 (10000 - 1.2346 x 190.07), position avg_cost 190.07 |
| 2 | Oversized buy returns 400 `insufficient_cash`, oversell or no position returns 400 `insufficient_shares`, with `{error, detail}` body and no state change | VERIFIED | Live run returned both bodies with 400. `test_insufficient_cash_leaves_state_unchanged`, `test_trade_insert_failure_rolls_back_cash_and_position`, `test_oversell_400_and_state_unchanged` pass. Reads precede writes inside the one `db.write()` transaction |
| 3 | ` aapl ` accepted as AAPL; malformed ticker 400 `invalid_ticker`; qty 0/negative/NaN 400 `invalid_quantity`; 1.23456 stored 1.2346; off-watchlist ticker trades; Massive no-quote 404 `unknown_ticker`, upstream failure 502 `market_unavailable` | VERIFIED | `tickers.py` read. Live run: padded lowercase ticker stored as AAPL, quantity stored 1.2346. `ensure_price` maps `BadResponse`/`HTTPError` to 502 with a generic detail (upstream text only logged) and `validate_ticker` False to 404. Tests `test_unknown_ticker_404`, `test_massive_bad_response_502_generic`, `test_massive_http_error_502_generic`, `test_off_watchlist_ticker_trades` pass |
| 4 | `GET /api/portfolio` returns cash, total value, unrealized P&L and per-position fields that match a hand calculation, including a sale at a loss | VERIFIED for priced positions; PARTIAL for unpriced (see CR-01) | `test_loss_scenario_hand_calculated` and `test_get_portfolio_hand_loss_over_http`: cash 8250.0, total 9600.0, unrealized -300.0, pct_change -0.181818. Live response shape matches. `total_unrounded` is the single valuation helper used by both `get_portfolio` and `record_snapshot`. The avg_cost fallback for an uncached held ticker is an accuracy gap |
| 5 | `GET /api/portfolio/history` returns the last 24 h oldest first; a snapshot appears right after each trade and about every 30 s; stopping the server exits cleanly | VERIFIED except real-signal shutdown (human item) | Live run: startup row 08:30:42, post-trade row 08:30:48, tick row 08:31:12 (about 30 s after the startup row), oldest first. `get_history` filters `recorded_at >= now - 24h` in SQL. Window test `test_history_window_excludes_25h_and_includes_23h` passes. Shutdown ordering (task cancelled and awaited, then source stop, then db close) is in `main.py` and covered by `test_shutdown_stops_source_after_snapshot_task_done`, `test_db_init_failure_stops_source_and_closes_db`, `test_failed_source_start_creates_no_task_and_closes_db`. A real Ctrl+C was not exercised |

**Score:** 4/5 criteria fully verified; SC4 partial on the CR-01 edge; 1 behavior-unverified item (real-signal shutdown).

### Plan must-haves not covered by the roadmap SCs

| Truth | Status | Evidence |
|-------|--------|----------|
| Each accepted trade inserts exactly one snapshot after commit; a rejected trade inserts none | VERIFIED | `execute_trade` calls `record_snapshot` after the write block; `test_rejected_trade_writes_no_snapshot`, live run |
| Trade route and later chat share `execute_trade` | VERIFIED | `routes/portfolio.py` calls `services.portfolio.execute_trade`. `test_route_calls_shared_execute_trade` is an identity check only (IN-10), but the code is a direct call |
| Unknown path, wrong method, missing field return `{error, detail}` | VERIFIED | `errors.py` has three handlers; `test_errors.py` passes. Unhandled exceptions are not covered (WR-02) |
| `sync_tracked` restored and necessary | VERIFIED | `tracking.py`; called in `finally` in `execute_trade`; SUMMARY mutation evidence matches tests `test_sync_tracked_drops_fully_sold_offwatchlist_ticker`, `test_rejected_new_ticker_is_untracked` |
| Snapshot loop survives a failing snapshot | VERIFIED | `snapshot_loop` catches `Exception` only, so `CancelledError` still ends it. Test `test_loop_survives_failing_snapshot` passes |

### Key Link Verification

The tool reported "target not referenced" for 02-02 and 02-03 because those targets were created in the same wave. Confirmed in code:

| From | To | Via | Status |
|------|----|-----|--------|
| `routes/portfolio.py` | `services/portfolio.py` | imports and calls `execute_trade`, `get_portfolio`, `get_history` with `request.app.state` db, cache, source | WIRED |
| `services/portfolio.py` | `database.py` | reads via `db.query` (reader connection), writes via `db.write()` | WIRED |
| `main.py` | `services/snapshots.py` | `asyncio.create_task(snapshots.snapshot_loop(db, cache, snapshots.INTERVAL_SECONDS))` after `source.start` | WIRED |
| `services/snapshots.py` | `services/portfolio.py` | `record_snapshot` awaited in the loop, no write block of its own | WIRED |
| `main.py` | market source | `source.stop()` in `finally`, after the task is cancelled and awaited, before `db.close()` | WIRED |
| `main.py` | `errors.py`, `routes/portfolio.py` | `register_handlers(app)`, `include_router(portfolio.router)` | WIRED |

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|----------|------|--------|-----------|--------|
| `GET /api/portfolio` | positions, cash | `db.query` on `positions`, `users_profile`; price from `PriceCache` | Yes (live run) | FLOWING, with the avg_cost fallback for uncached tickers (CR-01) |
| `GET /api/portfolio/history` | snapshots | `portfolio_snapshots` rows | Yes (3 rows in live run) | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Full suite | `uv run --extra dev pytest -q` | 288 passed in 7.40 s | PASS |
| Lint | `uv run --extra dev ruff check app/ tests/` | All checks passed | PASS |
| Live buy, portfolio, history, rejections | uvicorn on port 8765, temp `DB_PATH`, simulator; curl | All responses as specified; log shows 200, 200, 200, 400, 400, 200 | PASS |
| 30 s snapshot tick | History re-read after 32 s | New row at about +30 s | PASS |
| CR-01 reproduction | Script: buy AAPL, `cache.remove`, `record_snapshot`, `get_portfolio` | `current_price 200.0 total_value 10000.0`; persisted snapshots `[10000.0, 10000.0]` (valued at cost basis with no price) | CONFIRMED defect |
| Clean Ctrl+C shutdown | not possible here | I terminated the process with taskkill | SKIP, human item |

The server and temp files were cleaned up afterwards (no listener on port 8765).

### Probe Execution

No probes declared in the plans and none exist under `scripts/*/tests/`. Step skipped.

### Requirements Coverage

All 19 phase IDs are declared in the PLAN frontmatter (02-01: API-01, API-02, TRADE-01..10, SNAP-02, TEST-02; 02-02: PORT-01..03, TEST-02; 02-03: FOUND-05, SNAP-01) and match ROADMAP and REQUIREMENTS.md. No orphans: every Phase 2 row in REQUIREMENTS.md is claimed by a plan.

| Requirement | Source Plan | Status | Evidence |
|-------------|-------------|--------|----------|
| FOUND-05 | 02-03 | SATISFIED (real-signal shutdown is a human item) | `main.py` finally order; shutdown tests |
| API-01 | 02-01 | SATISFIED for handled errors; WR-02 gap for unhandled exceptions | `errors.py`, `test_errors.py` |
| API-02 | 02-01 | SATISFIED | `STATUS` map matches the spec exactly; test_status_map_values |
| TRADE-01 | 02-01 | SATISFIED | live run, tracer test |
| TRADE-02 | 02-01 | SATISFIED | `normalize_ticker`; live run |
| TRADE-03 | 02-01 | SATISFIED | `normalize_quantity`; live run (1.2346) |
| TRADE-04 | 02-01 | SATISFIED | live 400; state-unchanged tests. Sub-cent tolerance (WR-04) noted |
| TRADE-05 | 02-01 | SATISFIED | live 400; oversell and no-position tests |
| TRADE-06 | 02-01 | SATISFIED | weighted-average tests |
| TRADE-07 | 02-01 | SATISFIED | full-sell test, fractional dust test |
| TRADE-08 | 02-01 | SATISFIED | one `db.write()` transaction; rollback test with injected insert failure |
| TRADE-09 | 02-01 | SATISFIED | off-watchlist test; Massive 404/502 mapped |
| TRADE-10 | 02-01 | SATISFIED | single `execute_trade` used by the route |
| PORT-01 | 02-02 | SATISFIED | live response shape; tests |
| PORT-02 | 02-02 | SATISFIED for priced positions; CR-01 for unpriced | hand-calculated tests |
| PORT-03 | 02-02 | SATISFIED | window and ordering tests; live run |
| SNAP-01 | 02-03 | SATISFIED for tick cadence; CR-01 affects row value when prices are missing | live 30 s tick; loop tests |
| SNAP-02 | 02-01 | SATISFIED | live post-trade row; tests |
| TEST-02 | 02-01, 02-02 | SATISFIED | hand-calculated buy, sell, weighted average, full and partial sell, oversell, insufficient cash and sell-at-loss tests |

### Code Review Findings Weighed Against the Goal

| ID | Finding | Verdict for "accurate portfolio and history" |
|----|---------|----------------------------------------------|
| CR-01 | avg_cost fallback valued and persisted | Reproduced, so it is recorded as the one gap. It is reachable only with a held ticker and no cached price (Massive startup failure or outage). It was a deliberate plan decision (A2), so the developer may accept it via override, but the persisted history becomes wrong for up to 24 h |
| WR-01 | Snapshot failure after commit gives 500 on an executed trade, and a retry double-executes | Real by code reading (`record_snapshot` is outside any try block). Rare, because a snapshot insert failing right after a successful trade write is unlikely. Warning; fix by writing the snapshot in the trade transaction |
| WR-02 | No catch-all handler | Real by code reading; violates API-01 for unexpected failures only. Warning |
| WR-03 | A cached price of 0.0 is accepted at fill and later divides by zero | Real by code reading (`price is None` is the only check, `value_position` divides by `avg_cost`). Needs a source publishing 0.0, so unlikely. Warning |
| WR-04 | 1e-6 overdraft tolerance, cash never rounded to cents | Real by code reading. Cash can go to about -0.000001; no money-rule spec exists. Warning |
| WR-05 | `sync_tracked` outside the lock, correctness rests on "no await" | Safe today, fragile later (Phase 3 and 6 add callers). Warning |
| WR-06 | Overspend test cannot fail if the lock is removed | Test-quality gap. The lock is not independently proven, but no roadmap criterion depends on it. Warning |
| IN-01..10 | Cleanup items | Informational. IN-08 (unbounded snapshot growth) matches HIST-01, already deferred to v2 |

### Anti-Patterns Found

No TBD, FIXME or XXX markers under `backend/app`. No stub implementations. The one substantive anti-pattern is the silent fallback in `value_position` (CR-01). The stray `NUL` file in the repo root is outside this phase.

### Human Verification Required

1. **Real Ctrl+C shutdown.** From `backend/`, run `uv run uvicorn app.main:app`, buy once with curl, GET `/api/portfolio/history`, press Ctrl+C. Expected: the log ends with application shutdown complete and no traceback. Why human: I could start the server and exercise the API, but not deliver a console SIGINT on Windows; shutdown ordering is otherwise covered only through TestClient.

### Gaps Summary

The phase delivers its stated behavior: trades, the error contract, portfolio reads, 24 h history and the 30 s snapshot task all work end to end against a live process, and the 288-test suite and ruff pass. One gap blocks calling the history and portfolio "accurate" without qualification. CR-01: with a held ticker missing from the price cache, the portfolio shows cost basis as a live price and the snapshot task persists that wrong total. I reproduced it. It follows a documented plan assumption, so the choice is the developer's: close it with a small fix plan (skip snapshots while prices are missing, stop presenting avg_cost as a quote), or accept it with an override such as the one below. If accepted, the status becomes `human_needed` for the Ctrl+C check only.

```yaml
overrides:
  - must_have: "A user can read an accurate portfolio and value history"
    reason: "Held ticker without a cached price is valued at avg_cost by design (assumption A2); to be revisited if Massive outages matter"
    accepted_by: "{name}"
    accepted_at: "{ISO timestamp}"
```

The review warnings WR-01 to WR-06 are not blocking criteria, but WR-01, WR-02 and WR-05 are cheap to fix before Phase 3 and Phase 6 add more callers of `execute_trade`.

---

_Verified: 2026-11-19_
_Verifier: Claude (gsd-verifier)_
