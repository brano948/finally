---
phase: 02-portfolio-trading-and-snapshots
verified: 2026-11-19T13:00:00Z
status: human_needed
score: 5/5 roadmap success criteria verified (SC5 real-signal shutdown is a human item)
covered_files:
  - .planning/phases/02-portfolio-trading-and-snapshots/02-01-PLAN.md
  - .planning/phases/02-portfolio-trading-and-snapshots/02-01-SUMMARY.md
  - .planning/phases/02-portfolio-trading-and-snapshots/02-02-PLAN.md
  - .planning/phases/02-portfolio-trading-and-snapshots/02-02-SUMMARY.md
  - .planning/phases/02-portfolio-trading-and-snapshots/02-03-PLAN.md
  - .planning/phases/02-portfolio-trading-and-snapshots/02-03-SUMMARY.md
  - .planning/phases/02-portfolio-trading-and-snapshots/02-04-PLAN.md
  - .planning/phases/02-portfolio-trading-and-snapshots/02-04-SUMMARY.md
  - .planning/phases/02-portfolio-trading-and-snapshots/02-05-PLAN.md
  - .planning/phases/02-portfolio-trading-and-snapshots/02-05-SUMMARY.md
  - backend/app/errors.py
  - backend/app/main.py
  - backend/app/routes/portfolio.py
  - backend/app/services/portfolio.py
  - backend/app/services/pricing.py
  - backend/app/services/snapshots.py
  - backend/app/services/tickers.py
  - backend/app/services/tracking.py
covered_digest: "v4:sha256:186cfefa7ab903b4349cb902050c13721642f3d0d45fb811d95fe314250cf41f"
behavior_unverified: 1
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 4/5
  gaps_closed:
    - "CR-01: avg_cost fallback valued and persisted an unpriced held ticker (plan 02-04)"
    - "WR-01: snapshot failure after commit gave 500 on an executed trade (plan 02-05)"
    - "WR-02: no catch-all handler, unhandled errors lacked the contract body (plan 02-05)"
    - "WR-03: a cached price of 0.0 was accepted at fill (plan 02-05)"
  gaps_remaining: []
  regressions: []
gaps: []
deferred:
  - truth: "A held ticker that can never be priced (delisted, Massive) leaves GET /api/portfolio at 502 and the position unsellable"
    addressed_in: "Phase 3 / Phase 5 (reset endpoint, frontend 502 tolerance)"
    evidence: "Review WR-01 (02-REVIEW.md) and AR-02-05 in 02-SECURITY.md: recorded as open, recovery is POST /api/portfolio/reset (Phase 3 RESET-01). Not a Phase 2 success criterion; Massive-only edge"
behavior_unverified_items:
  - truth: "Stopping the server while the snapshot task runs exits cleanly under a real uvicorn process (SC5, FOUND-05)"
    test: "From backend/, run uv run uvicorn app.main:app, buy once with curl, GET /api/portfolio/history, press Ctrl+C"
    expected: "Snapshot task cancelled and awaited, source stopped, database closed; log ends with application shutdown complete and no traceback"
    why_human: "Tests prove ordering through TestClient lifespan with spies; a real console SIGINT on Windows is not exercised by any test and cannot be sent from this agent"
human_verification:
  - test: "Run uvicorn from backend/, buy once with curl, GET /api/portfolio/history, then press Ctrl+C in the console"
    expected: "Log ends with application shutdown complete and no traceback or CancelledError noise"
    why_human: "Real SIGINT delivery on Windows cannot be sent from this agent"
---

# Phase 2: Portfolio, Trading and Snapshots Verification Report

**Phase Goal:** A user can buy and sell at the current price through the REST API and read an accurate portfolio and value history
**Verified:** 2026-11-19
**Status:** human_needed
**Re-verification:** Yes, after gap closure (plans 02-04 and 02-05). The earlier report found one gap (CR-01).

## Goal Achievement

All four gap-closure targets are closed in the code (read directly, not taken from the SUMMARYs), the full suite and lint pass, and the five roadmap success criteria hold. The only open item is a manual real Ctrl+C shutdown check.

### Gap Closure Confirmed in Code

| Gap | Code evidence | Test evidence (run by hand) | Status |
|-----|---------------|-----------------------------|--------|
| CR-01 valuation at avg_cost | `value_position` (portfolio.py:127-131) raises `AppError("market_unavailable")` when `cache.get_price` is None; no avg_cost fallback remains. `insert_snapshot` (:177-193) calls `unpriced_tickers` first, logs "snapshot skipped, no price for held tickers" and returns without inserting. `record_snapshot` and the trade path both go through it | `test_failed_startup_poll_writes_no_snapshot_row` (real lifespan, empty cache), `test_snapshot_skipped_when_held_ticker_unpriced`, `test_position_without_cached_price_raises_market_unavailable`, `test_get_portfolio_unpriced_held_ticker_502`: all pass | CLOSED |
| WR-01 snapshot after commit | `execute_trade` (portfolio.py:46-54) calls `insert_snapshot(conn, cache)` inside the `db.write()` block after `insert_trade`; no post-commit `record_snapshot` call remains in the trade path | `test_snapshot_failure_rolls_back_trade`, `test_unpriced_other_holding_trade_succeeds_without_snapshot`: pass | CLOSED |
| WR-03 zero price at fill | portfolio.py:49 `if price is None or price <= 0: raise AppError("market_unavailable")` before any write | `test_zero_cached_price_rejected_without_state_change`, `test_zero_cached_price_buy_502`: pass | CLOSED |
| WR-02 catch-all handler | `errors.py:51-54` `unexpected_error_handler` returns `{"error": "internal_error", "detail": "unexpected server error"}` with 500 and logs the traceback; registered for `Exception` at :62; `STATUS` unchanged | `test_unhandled_error_returns_contract_500`: passes | CLOSED |

### Observable Truths (ROADMAP success criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Buy lowers cash by qty x cache price, creates a position; second buy weighted avg_cost; partial sell keeps avg_cost; full sell deletes row | VERIFIED | `apply_buy` / `apply_sell` read directly (weighted average at :70-75, row delete at :99-100); weighted-average, partial-sell and full-sell tests in the passing suite |
| 2 | Oversized buy 400 `insufficient_cash`; oversell or no position 400 `insufficient_shares`; `{error, detail}` body; no state change | VERIFIED | Reads precede writes inside one `db.write()` transaction; `AppError` raised before any write; state-unchanged and rollback tests pass |
| 3 | Padded lowercase ticker accepted; malformed 400 `invalid_ticker`; qty 0/negative 400 `invalid_quantity`; 1.23456 stored 1.2346; off-watchlist tradable; Massive no-quote 404, upstream failure 502 | VERIFIED | `normalize_ticker` / `normalize_quantity` called first in `execute_trade`; `ensure_price` maps Massive outcomes; unknown-ticker, 502-generic and off-watchlist tests pass; earlier live run confirmed stored 1.2346 |
| 4 | `GET /api/portfolio` cash, total value, unrealized P&L and per-position fields match a hand calculation including a sale at a loss | VERIFIED | `get_portfolio` uses the single `total_unrounded` / `value_position` valuation; `test_loss_scenario_hand_calculated` and `test_get_portfolio_hand_loss_over_http` pass. The CR-01 partial is now closed: an unpriced held ticker yields a contract 502 instead of a fabricated price |
| 5 | History is last 24 h oldest first; snapshot right after each trade and about every 30 s; clean stop | VERIFIED except real-signal shutdown | `get_history` filters in SQL, `ORDER BY recorded_at ASC`; snapshot now committed with the trade; `snapshot_loop` every 30 s with `Exception`-only catch; `main.py` finally cancels and awaits the task, then `source.stop()`, then `db.close()`; shutdown tests pass (14 targeted tests incl. `test_shutdown.py`). Real Ctrl+C not exercised (human item) |

**Score:** 5/5 criteria verified in code and tests; 1 behavior-unverified item (real-signal shutdown, routed to human).

### Required Artifacts and Key Links

All artifacts from the earlier report still exist and are wired (routes to services, services to `db.query` / `db.write()`, `main.py` to `snapshot_loop` and `register_handlers`). The regression check found no change except the intended edits in `portfolio.py` and `errors.py`. `git status` shows no uncommitted changes under `backend/app` or `backend/tests`. `git diff` for the market package was reported empty by the plans.

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|----------|------|--------|-----------|--------|
| `GET /api/portfolio` | positions, cash, prices | `db.query` plus `PriceCache`; missing price now raises instead of substituting | Yes | FLOWING |
| `GET /api/portfolio/history` | snapshots | `portfolio_snapshots` rows written by trade path and loop | Yes | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Full suite | `uv run --extra dev pytest -q` (backend/) | 296 passed in 8.80 s | PASS |
| Lint | `uv run --extra dev ruff check app/ tests/` | All checks passed | PASS |
| Gap-closure tests plus shutdown | named tests for CR-01, WR-01, WR-02, WR-03 and `tests/api/test_shutdown.py` | 14 passed | PASS |
| Debt markers | grep `TBD|FIXME|XXX` under `backend/app` | none | PASS |
| Clean Ctrl+C shutdown | requires a real console | not possible here | SKIP, human item |

The known flaky `test_latest_snapshot_matches_valuation` (Windows clock resolution, recorded in `deferred-items.md`) did not fail in this run.

### Probe Execution

No probes declared in the plans and none exist under `scripts/*/tests/`. Step skipped.

### Requirements Coverage

All 19 phase requirement IDs (FOUND-05, API-01, API-02, TRADE-01..10, PORT-01..03, SNAP-01, SNAP-02, TEST-02) are claimed by plans 02-01 to 02-05 and implemented; no orphans. FOUND-05 is satisfied apart from the real-signal check.

Housekeeping warning (not a goal gap): `.planning/REQUIREMENTS.md` still shows many Phase 2 rows as unchecked with traceability status "Gaps Found" (FOUND-05, API-02, TRADE-02..07, TRADE-09, TRADE-10, PORT-03). These are stale from the earlier verification and should be flipped to Complete by the orchestrator when the phase is closed (FOUND-05 after the human check).

### Code Review Findings Weighed Against the Goal

| ID | Finding | Verdict |
|----|---------|---------|
| WR-01 (re-review) | A held ticker that can never be priced leaves `GET /api/portfolio` at 502 and the position unsellable (Massive only) | Real by code reading (`validate_ticker` False raises `unknown_ticker` on sell). Reachable only with Massive delisting or dropped data; recorded open in 02-REVIEW-DISPOSITION and accepted as AR-02-05. Recovery is reset (Phase 3). Deferred, not a Phase 2 success-criterion failure |
| IN-01 | Price-validity guard only on the fill path (0 or NaN held price) | Not reachable today (simulator positive, parser drops falsy prices). Info, deferred |
| IN-02 | Traceback logged twice (handler plus uvicorn) | Cosmetic. Deferred |
| IN-03 | Test hygiene (no-op commits, missing caplog assertion, narrow zero-price parametrization) | Test quality only. Deferred |

Earlier deferred items WR-04, WR-05, WR-06 and IN-01 to IN-10 of the first review are unchanged. WR-05 and WR-06 should be revisited before Phase 3 and Phase 6 add callers of `execute_trade`.

### Anti-Patterns Found

None blocking. No TBD, FIXME or XXX markers under `backend/app`; no stub implementations. The avg_cost fallback anti-pattern is removed.

### Human Verification Required

1. **Real Ctrl+C shutdown.** From `backend/`, run `uv run uvicorn app.main:app`, buy once with curl, GET `/api/portfolio/history`, press Ctrl+C. Expected: the log ends with application shutdown complete and no traceback. Why human: a console SIGINT on Windows cannot be delivered by this agent; shutdown ordering is covered only through TestClient lifespan tests with spies.

### Gaps Summary

No gaps. CR-01, WR-01, WR-02 and WR-03 are closed in the code and pinned by passing tests, the suite is green at 296 and lint is clean. The status is `human_needed` solely because of the manual Ctrl+C check; the open code-review items (unpriceable held ticker, IN-01 to IN-03) are recorded and deferred to later phases.

---

_Verified: 2026-11-19_
_Verifier: Claude (gsd-verifier)_
