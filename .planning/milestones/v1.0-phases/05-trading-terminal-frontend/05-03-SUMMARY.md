---
phase: 05-trading-terminal-frontend
plan: 03
subsystem: ui
tags: [react, eventsource, sse, vitest, typescript]

requires:
  - phase: 05-trading-terminal-frontend
    provides: Vitest setup and frontend scaffold from plan 05-01
provides:
  - usePrices connection state machine (nextStatus, DOWN_AFTER_MS, REOPEN_MS)
  - flashClass and flashHoldMs pure flash decision
  - positionView, weights, pnlFill portfolio math
  - errorMessage with fixed copy constants and typed api.trade
  - Backend-matching Price, Position, WatchItem fields and TradeResult
affects: [05-04, 05-05, 05-06, 05-07]

actuals:
  tokens: 5155
  tasks: 3
  commits: 3

plan_head_before: 131caa930bfb34c605518d295e4602f7966cf855
plan_head_after: 13da0fd96200c7a713eaed1a632acf70d4b9a75f

tech-stack:
  added: []
  patterns:
    - "Pure transition function (nextStatus) driven by a thin effect, tested with a FakeEventSource and fake timers"
    - "Flash decision compares raw numbers only, never the payload direction field"

key-files:
  created:
    - frontend/lib/flash.ts
    - frontend/lib/portfolio.ts
    - frontend/__tests__/status.test.ts
    - frontend/__tests__/prices.test.ts
    - frontend/__tests__/flash.test.tsx
    - frontend/__tests__/portfolio.test.ts
    - frontend/__tests__/api.test.ts
  modified:
    - frontend/lib/usePrices.ts
    - frontend/lib/types.ts
    - frontend/lib/api.ts
    - frontend/__tests__/watchlist.test.tsx

key-decisions:
  - "pnlFill alpha is rounded to hundredths so the rgba string is clean (0.6, not 0.6000000000000001)"
  - "A closed error closes the source and reopens after 2000 ms; a connecting error arms one 5000 ms down timer"
  - "Only 400 and 404 pass the server detail through; 500, 502 and network failures use fixed copy"

patterns-established:
  - "Status changes go through nextStatus on every open, error and timeout path"

requirements-completed: [UI-02, UI-03, UI-04, UI-06, UI-09, UI-10, TEST-03]

coverage:
  - id: D1
    description: "Connection status state machine: open, connecting error with 5000 ms down timer, closed error with 2000 ms reopen, unmount cleanup"
    requirement: "UI-02"
    verification:
      - kind: unit
        ref: "frontend/__tests__/status.test.ts (6 tests)"
        status: pass
    human_judgment: false
  - id: D2
    description: "120-point sparkline buffer: boundary, adjacency, empty, ordering, unrounded precision"
    requirement: "UI-03"
    verification:
      - kind: unit
        ref: "frontend/__tests__/prices.test.ts (6 tests)"
        status: pass
    human_judgment: false
  - id: D3
    description: "Flash decision and hold duration from raw prices"
    requirement: "UI-04"
    verification:
      - kind: unit
        ref: "frontend/__tests__/flash.test.tsx (5 tests)"
        status: pass
    human_judgment: false
  - id: D4
    description: "Position view, weights and pnlFill math"
    requirement: "UI-06"
    verification:
      - kind: unit
        ref: "frontend/__tests__/portfolio.test.ts (10 tests)"
        status: pass
    human_judgment: false
  - id: D5
    description: "Error copy mapping and typed trade response"
    requirement: "UI-09"
    verification:
      - kind: unit
        ref: "frontend/__tests__/api.test.ts (4 tests)"
        status: pass
      - kind: other
        ref: "grep -F of each copy constant against 05-UI-SPEC.md, 1 match each"
        status: pass
    human_judgment: false

duration: 5min
completed: 2026-11-22
status: complete
---

# Phase 5 Plan 03: Frontend Data Layer Summary

**EventSource connection state machine with pure nextStatus and two timers, plus flash, portfolio math and error-copy helpers, all unit tested (34 frontend tests passing).**

## Performance

- **Duration:** 5 min
- **Started:** 2026-11-22T16:23:46Z
- **Completed:** 2026-11-22T16:28:07Z
- **Tasks:** 3
- **Files:** 11 (7 created, 4 modified)

## Accomplishments

- usePrices now maps open, connecting-error, closed-error and timeout events through nextStatus. A connecting error arms one 5000 ms timer that moves reconnecting to disconnected; a closed error closes the source and reopens after 2000 ms; unmount clears both timers and closes the source.
- appendPoint buffer is covered at the 119/120/121 boundary, with equal adjacent prices, empty input, ordering and unrounded precision.
- flash.ts and portfolio.ts hold the pure flash decision, PositionView, weights and the pnlFill ramp for the visual plans.
- errorMessage and the three fixed copy constants match the UI-SPEC Copywriting Contract exactly; api.trade is typed as TradeResult and a rejected fetch throws the network copy.

## Task Commits

1. Task 1 (tracer): connection status path - `e691843`
2. Task 2: flash, portfolio helpers and additive types - `ff49ecd`
3. Task 3: error copy mapping and typed trade response - `13da0fd`

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] pnlFill alpha carried floating-point noise**
- **Found during:** Task 2
- **Issue:** `0.2 + 0.4 * 1` is `0.6000000000000001` in JavaScript, so pnlFill(-10) and pnlFill(25) produced `rgba(...,0.6000000000000001)` instead of the plan's `0.6`.
- **Fix:** Round alpha to hundredths: `Math.round((0.2 + 0.4 * strength) * 100) / 100`.
- **Files modified:** frontend/lib/portfolio.ts
- **Verification:** the pnlFill tests for 0, -10 and 25 pass.
- **Commit:** ff49ecd

**Total deviations:** 1 auto-fixed (1 bug). **Impact:** none on scope; the plan's stated values (0.2 and 0.6) are now what the function returns.

## Plan figures measured

- The plan estimated 40000 tokens; the realized diff is about 20.6K chars, roughly 5155 tokens on the chars/4 scale. The estimate was high by about 8x. Left for the orchestrator to weigh when calibrating.

## Issues Encountered

None.

## Known Stubs

None. The existing derived `percent` member of Position and the old `Heatmap` pnlFill export were left in place by design, as the plan prohibits touching those components until plans 05-04 and 05-06.

## Threat Flags

None. T-05-06 is mitigated: only 400 and 404 pass the server detail through, and api.test.ts covers the fixed copies. T-05-SC: `git diff` over frontend/package.json, frontend/package-lock.json and backend/ is empty for this plan's commits.

## Next Phase Readiness

Ready for 05-04. Note that components still read the previous `pnlFill` in `components/Heatmap.tsx` and the `useFlash` hook in `components/Watchlist.tsx`; later plans switch them to the new lib helpers.

## Self-Check: PASSED

- All 11 listed files exist on disk.
- Commits e691843, ff49ecd and 13da0fd are on the branch (3 commits measured from the ledger).
- Plan-level verification: `npm --prefix frontend test` 6 files, 34 tests pass; lint exit 0; `tsc --noEmit` exit 0; package and backend diff empty.
- `git ls-files .env NUL` returns nothing.
