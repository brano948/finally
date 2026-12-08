---
phase: 04-live-price-stream
plan: 02
subsystem: testing
tags: [sse, price-cache, tracked-set, market-closed, massive]

requires:
  - phase: 04-live-price-stream
    provides: stream route mounted in create_app, mounted-route test helpers
provides:
  - tracked-set proof through the mounted stream (traded, held-removed, unheld-removed)
  - Massive 60 second market_closed boundary pinned on the real PriceCache clock
affects: [frontend-sse-client]

actuals:
  tokens: 2500
  tasks: 2
  commits: 2

tech-stack:
  added: []
  patterns:
    - "Clock-dependent tests patch app.market.cache.time.time inside synchronous bodies only"

key-files:
  created: []
  modified:
    - backend/tests/api/test_stream_api.py
    - backend/tests/market/test_stream.py

key-decisions:
  - "A4: tracked-set test asserts stream membership only, never a price for FrozenSource-seeded tickers"
  - "A5: unstarted MassiveDataSource only supplies is_live_market; no network call"
  - "A6: boundary pinned at strict greater-than: 60.0 open, 60.01 closed"
  - "A7: reset is not covered here (owned by phase 3 plan 03-02)"
  - "A8: stale clock is a PriceCache concern; no poller started"

requirements-completed: [SSE-01, SSE-03]

coverage:
  - id: D1
    description: "A ticker bought off the watchlist, and a held ticker removed from the watchlist, stay in the stream; an unheld removed ticker leaves it"
    requirement: SSE-01
    verification:
      - kind: unit
        ref: "backend/tests/api/test_stream_api.py#test_stream_follows_tracked_set"
        status: pass
    human_judgment: false
  - id: D2
    description: "Massive market_closed is false at exactly 60.0 s, true at 60.01 s, unchanged by a same-value rewrite, reset by a changed value; simulator never closed"
    requirement: SSE-03
    verification:
      - kind: unit
        ref: "backend/tests/market/test_stream.py#TestMarketClosedClock"
        status: pass
    human_judgment: false

duration: 8min
completed: 2026-11-20
status: complete
plan_head_before: 5d68e83752911bc24223683638e4e759141e3316
plan_head_after: f4fcd534d33f7904890440d0dfe724e21e1fe701
commits: 2
---

# Phase 4 Plan 02: Tracked Set and Stale Boundary Summary

**The mounted stream is proven to follow watchlist plus open positions through the REST routes, and the Massive 60 second market_closed rule is pinned on the real cache clock.**

## Accomplishments
- `test_stream_follows_tracked_set`: starts with the ten defaults; after buying PYPL (off-watchlist) it is in the stream; after buying AAPL and deleting it from the watchlist it stays; deleting unheld GOOGL removes it, with `market_closed` false. All requests assert HTTP 200.
- `TestMarketClosedClock` (4 tests, appended): boundary (60.0 open, 60.01 closed), same-value rewrite keeps the clock, changed value resets it (and stays open at +59 s), simulator never closed at +120 s.

## Task Commits
1. **Task 1: tracked-set sequence (tracer)** - `36990aa` (test)
2. **Task 2: Massive 60 s boundary class, phase gate** - `f4fcd53` (test)

## Test Results
- Collected: 344. Gate with the valuation test deselected: 343 passed, 1 deselected.
- `tests/market/test_stream.py`: 21 passed (17 existing, 4 new); `tests/api/test_stream_api.py`: 3 passed.
- ruff `check app/ tests/`: all checks passed.
- Separate run of `tests/services/test_valuation.py::test_latest_snapshot_matches_valuation`: 1 passed.
- Guards: no diff in `backend/app/market`, `pyproject.toml`, `uv.lock` against 9f92574; `test_stream.py` diff is 52 added, 0 deleted lines; no sleep in the new class.

## Deviations from Plan

None - plan executed exactly as written. Notes: the acceptance grep for `TestClient` in `test_stream_api.py` counts 1 because of the existing 04-01 module docstring (no import or use); the market test file has CRLF endings, and the appended class was written with CRLF to match.

## Issues Encountered
None.

## Known Stubs
None.

## Threat Flags
None. The process-wide time patch (T-04-04) is applied only in synchronous bodies and undone by monkeypatch; the full suite passes after it.

## Next Phase Readiness
Phase 4 plans complete; ready for phase verification.

## Self-Check: PASSED

- backend/tests/api/test_stream_api.py and backend/tests/market/test_stream.py modified; commits 36990aa and f4fcd53 are in HEAD history.
- All acceptance criteria of Tasks 1 and 2 re-run and passing.
