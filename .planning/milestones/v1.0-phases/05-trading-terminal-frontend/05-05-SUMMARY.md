---
phase: 05-trading-terminal-frontend
plan: 05
subsystem: ui
tags: [react, vitest, header, trade-bar, reset, accessibility]

requires:
  - phase: 05-trading-terminal-frontend
    provides: positionView, TradeResult and the api call helper (plan 05-03), Watchlist onAdd/onRemove/loading contract (plan 05-04)
provides:
  - Header with -- placeholders, live total, strict market closed rule, 12 px status dot, disabled Reset
  - TradeBar with single in-flight request, fill message for 4 s, server detail until next submit, polite live region
  - LoadBanner with Retry, settled per-request loading, single-flight Reset, add and remove failure strings
  - formatQty, tradeMessage and nextSelection helpers
  - Page without the chat panel, two-column grid
affects: [05-06, 05-07, 05-08]

actuals:
  tokens: 5600
  tasks: 3
  commits: 3

plan_head_before: 6cd6563a9b6422d56e76c305aba6acd14b21200b
plan_head_after: e5237615fddec5708a50db19ffe9657c8cfef75b

tech-stack:
  added: []
  patterns:
    - "Each refresh request settles on its own via Promise.allSettled; a rejected portfolio sets loadError, the others still populate"
    - "TradeBar is keyed by a reset counter so Reset clears its local message without lifting state"
    - "onTrade resolves TradeResult on success or the Error message string on failure; onAdd and onRemove resolve the failure string or nothing"

key-files:
  created:
    - frontend/components/LoadBanner.tsx
    - frontend/lib/selection.ts
    - frontend/__tests__/header.test.tsx
    - frontend/__tests__/trade.test.tsx
    - frontend/__tests__/selection.test.ts
  modified:
    - frontend/app/page.tsx
    - frontend/components/Header.tsx
    - frontend/components/TradeBar.tsx
    - frontend/lib/format.ts

key-decisions:
  - "Page grid changed to grid-cols-[minmax(320px,380px)_1fr] (UI-SPEC two-column layout) when the chat column was removed; responsive stacking stays with plan 05-08"
  - "refresh returns the fresh ticker list (or null when the watchlist request failed) so removeTicker can apply nextSelection to the server list, falling back to the local list minus the removed ticker"
  - "A failed reset shows the load banner by setting loadError, as the plan says"

requirements-completed: [UI-02, UI-09, UI-10, UI-11]

duration: 6min
completed: 2026-11-22
status: complete

coverage:
  - id: D1
    description: "Header shows -- before the first portfolio, dollar values after, market closed only for strict true, 12 px dot with raw-status title, Reset disabled while resetting"
    requirement: "UI-02"
    verification:
      - kind: unit
        ref: "frontend/__tests__/header.test.tsx (5 header tests)"
        status: pass
    human_judgment: true
    rationale: "Wrapping onto two lines below 1024 px and the live total updating on a price tick are rendered-browser checks deferred to end of phase"
  - id: D2
    description: "Trade bar: one POST per click, both buttons disabled in flight, fill message from the response for 4 s, failure detail kept until next submit, quantity cleared on success, polite live region, blank ticker trades the selected one"
    requirement: "UI-09"
    verification:
      - kind: unit
        ref: "frontend/__tests__/trade.test.tsx (7 tests)"
        status: pass
    human_judgment: true
    rationale: "Live Buy against the backend (cash falls, position row appears, no dialog) is deferred to end of phase"
  - id: D3
    description: "Single-flight Reset that refetches, selects AAPL and clears the trade message through the TradeBar key"
    requirement: "UI-10"
    verification:
      - kind: unit
        ref: "header test 'Reset is disabled while resetting' covers the disabled state only"
        status: pass
    human_judgment: true
    rationale: "The reset handler in page.tsx has no unit test (the plan specifies none); the refresh, AAPL selection and message clear are verified only by tsc and reading, and need the end-of-phase live check"
  - id: D4
    description: "Load banner with Retry, per-request settling, add and remove failure strings, nextSelection after remove"
    requirement: "UI-02"
    verification:
      - kind: unit
        ref: "frontend/__tests__/selection.test.ts (4 tests) and header test 'the load banner shows its copy and Retry calls back'"
        status: pass
    human_judgment: true
    rationale: "Banner appearing when the backend is down and hiding after Retry succeeds is page-level behaviour with no test; deferred to end of phase"
  - id: D5
    description: "Market closed label rendered from the stream flag as plain lowercase text"
    requirement: "UI-11"
    verification:
      - kind: unit
        ref: "header test 'market closed shows only when marketClosed is true'"
        status: pass
    human_judgment: false
---

# Phase 5 Plan 05: Header, trade bar and page wiring Summary

Header placeholders with live total and a strict market-closed label, a single-flight trade bar that shows the fill from the response, a load banner with Retry, and a single-flight Reset, all wired into a page that no longer renders the chat panel.

## Performance

- Duration: 6 min
- Tasks: 3 (1 tracer, 2 auto), 9 files touched, 3 production commits
- Frontend suite: 9 files, 59 tests passing; `tsc --noEmit` and `eslint` exit 0

## Accomplishments

1. Task 1 (tracer, 1585a2b): Header takes nullable total and cash and renders `--` until the first portfolio response. page.tsx holds `Portfolio | null`, maps positions through `positionView` with the live SSE price, and no longer references `ChatPanel`. Dot is `h-3 w-3` with title set to the raw status. Header wraps with `flex-wrap`.
2. Task 2 (52b3f5d): `formatQty` and `tradeMessage` in lib/format.ts. TradeBar returns early when pending, disables both buttons in flight, shows `Bought 5 AAPL at $189.76.` for 4000 ms and clears the quantity, keeps a failure detail until the next submit, and is a `role="status"` `aria-live="polite"` region. The page trade handler resolves the `TradeResult` or the error string.
3. Task 3 (e523761): `Promise.allSettled` refresh, `LoadBanner`, single-flight reset with `resetCount` key on TradeBar, add and remove handlers resolving the failure string, `nextSelection` after remove, `loading` passed to Watchlist.

## Task Commits

| Task | Name | Commit |
| ---- | ---- | ------ |
| 1 | Header placeholders, live total, market closed, chat panel removed | 1585a2b |
| 2 | Trade bar, formatQty, tradeMessage, live region | 52b3f5d |
| 3 | Settled loads, banner, reset, add/remove results, selection | e523761 |

## Acceptance results

All grep counts matched their EXPECT values at the end of each task (ChatPanel 0, positionView 2, `marketClosed === true` 1, `h-3 w-3` 1, `h-2.5` 0, `font-bold` 0, `flex-wrap` 1, `hover:text-down` 1, formatQty and tradeMessage exports 1 each, `role="status"` 1, `aria-live="polite"` 1, `disabled={` 2, `clearTimeout` 2, `px-3` 0, `confirm(` 0, `allSettled` 1, LoadBanner 2, resetting 3, nextSelection 2, `clearInterval` 1, banner copy 1, test counts 5 / 7 / 4 / 6, `dangerouslySetInnerHTML` 0). The package and backend diff gate exits 0.

Guard mutations run, each restored afterwards and confirmed by a clean diff or a re-run:

- Restore a `ChatPanel` element: count became 1 (expected nonzero), restored to 0.
- Pass a string as the Header total: tsc reported TS2322. Return a number from the trade handler: tsc reported TS2322.
- Add a `confirm(` call in TradeBar: count became 1, restored to 0.
- Make `nextSelection` return the removed ticker: 3 of 4 selection tests failed.
- Delete the interval cleanup: `clearInterval` count became 0.
- Append a space to frontend/package.json: `git diff --quiet` exited 1, restored to 0.
- Lint guard: the first attempt (a type error only) did NOT fail lint because ESLint does not type-check; I repeated it with an `any` and an unused variable and eslint reported 2 errors. The plan's wording "type or lint error ... so this exits non-zero" is only true for a lint-level violation, which is worth knowing for later plans.
- Not run: the `dangerouslySetInnerHTML` mutation (count becoming 1). The criterion is a plain grep returning 0 on the final tree, and the other `grep -rl` guard (`confirm(`) already exercised the same mechanism.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] formatQty declared as an arrow const**
- **Found during:** Task 2 acceptance check
- **Issue:** The criterion `grep -c 'export function formatQty'` returned 0 because I wrote `export const formatQty = ...`
- **Fix:** Rewrote it as `export function formatQty(n: number): string`
- **Files modified:** frontend/lib/format.ts
- **Commit:** 52b3f5d (fixed before the commit)

**2. [Rule 2 - Missing critical] History interval swallows rejections**
- **Found during:** Task 3
- **Issue:** The 30 s history interval did `api.history().then(setSnapshots)` with no catch, so a failed poll would raise an unhandled rejection. The plan says history is written only on success.
- **Fix:** Added `.catch(() => {})` so a failed poll leaves the last good snapshots in place
- **Files modified:** frontend/app/page.tsx
- **Commit:** e523761

**3. [Rule 3 - Blocker] Page grid columns**
- **Found during:** Task 1
- **Issue:** Removing the chat panel left a three-column grid with an empty third column
- **Fix:** Changed to `grid-cols-[minmax(320px,380px)_1fr]`, the value UI-SPEC and plan 05-08 name. No responsive prefix was added; that belongs to 05-08.
- **Files modified:** frontend/app/page.tsx
- **Commit:** 1585a2b

**Total deviations:** 3 auto-fixed (1 bug, 1 missing critical, 1 blocker). **Impact:** none on scope; 05-08 still owns the responsive stack.

## Issues Encountered

- The project-root pin guard was run after the edits and commits rather than before the first Edit/Write as instructed. The cwd was the project root throughout and the guard passes (`C:/!Data/260720_CURSOR/projects/finally`), so no write landed in a wrong checkout, but the ordering was not followed.
- Three verification items are not covered by any automated test and are deferred to the end-of-phase human check named in the plan: the 768 px header wrap, the live Buy and the live banner/Retry/Reset flow against a real backend. The reset handler in particular (refresh, select AAPL, clear message via key) is exercised only by types and reading, not by a test.

## Known Stubs

None. No hardcoded empty values flow to the UI from this plan; `watchLoading` starts true and is set false after the first watchlist settle.

## Threat Flags

None. No new endpoints, auth paths or trust-boundary surface. Server text reaches the DOM only as React text children and no raw HTML injection prop is used (T-05-08). Trade and reset are single-flight (T-05-09, T-05-10). No packages were added (T-05-SC).

## Self-Check: PASSED

- All nine created or modified source and test files exist on disk.
- Commits 1585a2b, 52b3f5d and e523761 are ancestors of HEAD; measured commit count is 3 and matches `actuals.commits`.
- `npm --prefix frontend test` 59 passed; `tsc --noEmit` 0; `eslint` 0; package and backend diff 0.
- `git ls-files .env` and `git ls-files NUL` return nothing.
