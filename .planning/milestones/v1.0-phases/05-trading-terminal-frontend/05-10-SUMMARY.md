---
phase: 05-trading-terminal-frontend
plan: 10
subsystem: ui
tags: [react, nextjs, vitest, error-states, gap-closure]

requires:
  - phase: 05-trading-terminal-frontend
    provides: Home page, LoadBanner and Header reset wiring (plans 05-01 to 05-08)
provides:
  - refresh shows the load banner when the watchlist or the portfolio request rejects (WR-02)
  - a failed reset shows its own banner, Could not reset your portfolio., with a Retry that repeats the reset (WR-03)
  - LoadBanner optional message prop with the default copy unchanged
  - six Home-level tests for load and reset error states
affects: [05-trading-terminal-frontend verification gap 2, review findings WR-02 and WR-03]

actuals:
  tokens: 2500
  tasks: 3
  commits: 2
plan_head_before: 11c89e42d509ec264b112b9c49dbbe2a28ea0bf9
plan_head_after: 3dbe0ccc214655cbeef4e2b45d12adbfe68bc2d2

tech-stack:
  added: []
  patterns: ["Separate failure flag per action (resetFailed) instead of overloading loadError", "vi.hoisted api mock object shared with vi.mock for Home-level tests"]

key-files:
  created:
    - frontend/__tests__/dashboard-errors.test.tsx
  modified:
    - frontend/app/page.tsx
    - frontend/components/LoadBanner.tsx

key-decisions:
  - "Reset failure gets its own resetFailed state and banner, not the trade-message region (deviates from UI-SPEC row 300)"
  - "Reset copy Could not reset your portfolio. is fixed text chosen by the planner; server detail is not shown"
  - "Reset banner takes the banner position; a load error already set is hidden while it shows"

requirements-completed: [UI-02, UI-10]

coverage:
  - id: D1
    description: "A rejected watchlist request shows the load banner and Retry reloads it"
    requirement: UI-02
    verification:
      - kind: unit
        ref: "frontend/__tests__/dashboard-errors.test.tsx#a rejected watchlist request shows the load banner and Retry reloads it"
        status: pass
    human_judgment: false
  - id: D2
    description: "A rejected portfolio request shows the load banner and Retry does not reset"
    requirement: UI-02
    verification:
      - kind: unit
        ref: "frontend/__tests__/dashboard-errors.test.tsx#a rejected portfolio request shows the load banner and Retry does not reset"
        status: pass
    human_judgment: false
  - id: D3
    description: "A failed reset shows the reset message, Retry repeats the reset and clears the banner"
    requirement: UI-10
    verification:
      - kind: unit
        ref: "frontend/__tests__/dashboard-errors.test.tsx#a failed reset shows the reset message, not the load message"
        status: pass
      - kind: unit
        ref: "frontend/__tests__/dashboard-errors.test.tsx#Retry on the reset message repeats the reset and clears the banner"
        status: pass
    human_judgment: false
  - id: D4
    description: "A successful reset shows no banner; a second Reset click in flight is ignored"
    requirement: UI-10
    verification:
      - kind: unit
        ref: "frontend/__tests__/dashboard-errors.test.tsx#a successful reset shows no banner"
        status: pass
      - kind: unit
        ref: "frontend/__tests__/dashboard-errors.test.tsx#a second Reset click while a reset is in flight is ignored"
        status: pass
    human_judgment: false
  - id: D5
    description: "Live check: with the backend stopped after page load Reset shows the reset banner; after restart Retry clears it"
    requirement: UI-10
    verification: []
    human_judgment: true
    rationale: "Plan defers this browser check to end-of-phase; unit tests cover the same flow with mocked requests"

duration: 6min
completed: 2026-11-22
status: complete
---

# Phase 5 Plan 10: Dashboard load and reset error states Summary

**refresh now raises the load banner when either the watchlist or the portfolio request rejects, and a failed reset shows its own Could not reset your portfolio. banner whose Retry repeats the reset, proven red then green (gap 2, WR-02, WR-03).**

## Performance

- **Duration:** about 6 min (not timed to the second)
- **Completed:** 2026-11-22
- **Tasks:** 3
- **Files modified:** 3 (1 created, 2 modified)

## Accomplishments
- WR-02: `setLoadError(p.status === "rejected" || w.status === "rejected")` in `refresh`, so an empty watchlist from a failed request is no longer silent and Retry reloads all three requests.
- WR-03: `resetFailed` state set in the `reset` catch branch and cleared when the next reset starts; the banner renders `LoadBanner message={RESET_ERROR} onRetry={reset}` in that case, otherwise the load banner with `onRetry={refresh}`.
- `LoadBanner` takes an optional `message` prop defaulting to `Could not load your portfolio.`; the Retry label and classes are unchanged and the header test passes untouched.
- Gate: 81 tests passed in 15 files, lint exit 0, `tsc --noEmit` exit 0.

## Red Evidence (Task 1, against the unmodified page.tsx and LoadBanner.tsx)

Command: `npm --prefix frontend test -- __tests__/dashboard-errors.test.tsx`

```
 FAIL  __tests__/dashboard-errors.test.tsx > a rejected watchlist request shows the load banner and Retry reloads it
TestingLibraryElementError: Unable to find an element with the text: Could not load your portfolio.. ...
 FAIL  __tests__/dashboard-errors.test.tsx > a failed reset shows the reset message, not the load message
TestingLibraryElementError: Unable to find an element with the text: Could not reset your portfolio.. ...
 FAIL  __tests__/dashboard-errors.test.tsx > Retry on the reset message repeats the reset and clears the banner
TestingLibraryElementError: Unable to find an element with the text: Could not reset your portfolio.. ...
 Test Files  1 failed (1)
      Tests  3 failed | 3 passed (6)
```

Tests 2, 5 and 6 passed on the committed code and guard behavior that must not regress. Green (Task 2): `dashboard-errors` plus `header` report 12 passed; full suite 81 passed in 15 files.

## Task Commits

1. **Task 1: Home-level error tests (red, tracer)** - `36f57ae` (test)
2. **Task 2: Watchlist-aware load error, reset failure banner, optional banner message (green)** - `3dbe0cc` (fix)
3. **Task 3: Frontend gates and scope checks** - verification only, no commit

**Plan metadata:** committed with this SUMMARY (docs).

## Files Created/Modified
- `frontend/__tests__/dashboard-errors.test.tsx` - six Home-level tests; hoisted api mock, usePrices mock, ResizeObserver stub, fireEvent only
- `frontend/app/page.tsx` - `RESET_ERROR` constant, `resetFailed` state, watchlist-aware load error, reset catch branch, banner conditional
- `frontend/components/LoadBanner.tsx` - optional `message` prop with the unchanged default

## Decisions Made
- Reset failure uses its own state and banner so Retry can repeat the reset, which the trade-message region cannot offer.
- The reset message is fixed text; server detail is not shown for it (T-05-18 accepted).

## UI-SPEC Deviation and Known Limitation

- **UI-SPEC row 300 deviation (for the user to confirm):** the row places Reset errors in the trade-message region. This plan places a Reset failure in the load-failure banner position instead, with its own copy and a Retry that repeats the reset. Row 263 is lifted so Retry on the load banner repeats the three initial requests.
- **Flagged planner assumption:** the copy `Could not reset your portfolio.` is new wording; the UI-SPEC copywriting contract has no reset-failure copy.
- **Known limitation:** while the reset banner shows, an already-set load error is hidden because the reset banner is rendered instead. The reset banner clears when the next reset starts, and after that reset completes the load error shows again if it is still set.

## Deviations from Plan

None - plan executed exactly as written. (The row 300 amendment above is specified in the plan itself, not an executor deviation.)

## Issues Encountered

None. The tracer feedback gate: Task 1 `<verify>` re-ran end-to-end and passed (red signal present, page.tsx and LoadBanner.tsx unchanged vs b335299), then expansion proceeded. CRLF line-ending warnings from git on the three files are the repo's existing autocrlf behavior.

## Known Stubs

None.

## Threat Flags

None. T-05-17 and T-05-19 mitigated by tests 3, 4 and 6; T-05-18 accepted (fixed copy); T-05-SC verified by the empty diff on `frontend/package.json` and `frontend/package-lock.json`.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Gap 2 closed. Deferred human check for end-of-phase: stop the backend after page load, click Reset and expect the reset banner; restart the backend and Retry should clear it.
- 05-10 is the last plan of phase 05; phase verification can run.

## Self-Check: PASSED

- `frontend/__tests__/dashboard-errors.test.tsx`, `frontend/app/page.tsx` and `frontend/components/LoadBanner.tsx` exist; commits 36f57ae and 3dbe0cc are ancestors of HEAD.
- Task 1 criteria: 6 `^test(` lines, 1 `vi.hoisted`, 1 `ResizeObserver`, 0 `user-event`, automated red check exit 0, page.tsx and LoadBanner.tsx diff clean at that point, layout and header test diff clean.
- Task 2 criteria: `w.status === "rejected"` 1, reset copy 1, `setResetFailed(true)` 1, `onRetry={reset}` 1, `onRetry={refresh}` 1, `setLoadError(true)` 0, `message?: string` 1, default copy 1, Retry label 1, data-testid count 15, dashboard-errors and header tests pass (12 passed).
- Task 3 criteria: full suite 81 passed in 15 files, lint exit 0, tsc exit 0, scope diff against b335299 clean for package files, api.ts, layout and header tests.
- `git ls-files .env NUL` returns nothing; no deletions in either task commit.

---
*Phase: 05-trading-terminal-frontend*
*Completed: 2026-11-22*
