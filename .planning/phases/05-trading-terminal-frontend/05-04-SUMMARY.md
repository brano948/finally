---
phase: 05-trading-terminal-frontend
plan: 04
subsystem: ui
tags: [react, tailwind, vitest, watchlist, flash, accessibility]

requires:
  - phase: 05-trading-terminal-frontend
    provides: flashClass and flashHoldMs from lib/flash.ts, widened Price type (plan 05-03)
provides:
  - Price flash driven by raw numeric change with 100 ms hold (500 ms under reduced motion) and CSS cascade ordering
  - Keyboard selectable watchlist rows with focus rings and selected-row left border
  - Loading, empty, add-error and remove-error states and a pinned Add form
  - onAdd and onRemove void-or-failure-string contract for plan 05-05
  - 96 by 24 Sparkline
affects: [05-05, 05-08]

actuals:
  tokens: 3400
  tasks: 3
  commits: 3

plan_head_before: 8cfb151d0aec240f22d48384fb3ec63b526f8cc3
plan_head_after: 011e53d932ec72b9c4fe15baeb198c557dee0797

tech-stack:
  added: []
  patterns:
    - "Flash class comes from flashClass on the raw previous and next numbers; the payload direction field is never read"
    - "flash-fade first, flash-up and flash-down after it with transition none so the later rules win the cascade"
    - "Server detail rendered only as a React text child"

key-files:
  created: []
  modified:
    - frontend/app/globals.css
    - frontend/components/Watchlist.tsx
    - frontend/components/Sparkline.tsx
    - frontend/__tests__/watchlist.test.tsx

key-decisions:
  - "Watchlist onAdd and onRemove resolve a string on failure and void on success; page.tsx stays unchanged until 05-05 because Promise of void is assignable"
  - "A failed add keeps the typed text and a successful add clears it (flagged assumption, UI-SPEC is silent on the failure case)"
  - "useFlash is no longer exported; it is private to Watchlist.tsx"

requirements-completed: [UI-03, UI-04]

duration: 8min
completed: 2026-11-22
status: complete

coverage:
  - id: D1
    description: "Price cell flashes up or down from the numeric change, holds 100 ms (500 ms reduced motion), restarts on a new change, ignores direction field, flashes on a one-thousandth change"
    requirement: "UI-04"
    verification:
      - kind: unit
        ref: "frontend/__tests__/watchlist.test.tsx (3 flash tests)"
        status: pass
    human_judgment: false
  - id: D2
    description: "CSS cascade: flash-fade before flash-up and flash-down, transition none on both, reduced-motion zero duration, tabular numerals on font-mono"
    requirement: "UI-04"
    verification:
      - kind: other
        ref: "grep counts on globals.css and flash-fade line order check, all as expected"
        status: pass
    human_judgment: true
    rationale: "jsdom cannot compute transitions; real-browser alpha and fade timing is deferred to the plan 05-08 backstop"
  - id: D3
    description: "Keyboard row selection, no-price row, selected border, no-wrap cells, enlarged remove target, 96 px sparkline"
    requirement: "UI-03"
    verification:
      - kind: unit
        ref: "frontend/__tests__/watchlist.test.tsx (Enter and Space test, no-price test)"
        status: pass
    human_judgment: true
    rationale: "Visible 2 px focus ring on Tab is a rendered-browser check deferred to end of phase"
  - id: D4
    description: "Loading and empty placeholders, disabled Add, add and remove detail under the form, pinned form with scrolling table"
    requirement: "UI-03"
    verification:
      - kind: unit
        ref: "frontend/__tests__/watchlist.test.tsx (6 state tests)"
        status: pass
    human_judgment: true
    rationale: "Form staying pinned while rows scroll with more than ten tickers needs a real layout; deferred to end of phase"
---

# Phase 5 Plan 04: Watchlist and flash Summary

**Watchlist with numeric-change price flash (100 ms, 500 ms under reduced motion), keyboard rows, loading and empty states, inline add and remove errors and a pinned Add form, plus a 96 px sparkline.**

## Accomplishments

- Tracer (Task 1): `useFlash` calls `flashClass` on the stored previous number and the new number, reads `matchMedia` at flash time, passes the result to `flashHoldMs`, and restarts the hold on each change. `globals.css` orders `.flash-fade` before `.flash-up` and `.flash-down` (both `transition: none`), adds a reduced-motion block and a tabular-nums `.font-mono` rule.
- Task 2: rows have `tabIndex={0}` and Enter or Space select; 2 px primary left border on the selected ticker cell; `whitespace-nowrap` on ticker, price and change cells; padded remove button; 2 px primary focus-visible outline on rows, remove button, input and Add button; Sparkline width 96.
- Task 3: `loading` prop with an internal `WatchlistEmpty`; `onAdd` and `onRemove` resolve `string | void`; Add disabled while blank or pending; error line (14 px, down colour) cleared by the next keystroke; table in an `overflow-y-auto` area with the form `shrink-0` beneath.
- Eleven tests in `watchlist.test.tsx`.

## Task Commits

1. Task 1 (tracer): `1811b11` feat(05-04): flash path from numeric price change to cell class and CSS cascade
2. Task 2: `af09fbd` feat(05-04): keyboard row selection, focus rings, selected border, 96px sparkline
3. Task 3: `011e53d` feat(05-04): watchlist loading/empty states, add and remove errors, pinned form

Tracer gate: the `<verify>` ran green (3 flash tests, lint, cascade order) before expansion.

## Verification

- `npm --prefix frontend test`: 6 files, 42 tests passed. `watchlist.test.tsx` holds 11.
- `npm --prefix frontend run lint`: exit 0. `npx tsc --noEmit`: exit 0.
- Acceptance greps: `transition: none` 2, `prefers-reduced-motion` 1, `tabular-nums` 1, `flashClass(` 1, `flashHoldMs(` 1, `matchMedia` 1, `flash-fade` in Watchlist.tsx 1, `tabIndex={0}` 1, `onKeyDown` 1, `whitespace-nowrap` 3, `border-primary` 1, `focus-visible:outline-primary` 4, `width={96}` 1, `width={80}` 0, `overflow-y-auto` 1, `disabled={` 1, copy strings 1 each, `dangerouslySetInnerHTML` files 0.
- `git diff --quiet -- frontend/package.json frontend/package-lock.json backend`: exit 0.
- Guard mutations listed in the criteria were not executed; the checks were run on the final tree only.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Older test calls no longer matched the new onRemove type**
- **Found during:** Task 3 (tsc run)
- **Issue:** Three `onRemove={() => {}}` call sites in `watchlist.test.tsx` failed `tsc` against `(t: string) => Promise<string | void>`.
- **Fix:** Changed them to `async () => {}`.
- **Files modified:** frontend/__tests__/watchlist.test.tsx
- **Commit:** 011e53d

**Total deviations:** 1 auto-fixed (1 type fix in tests). **Impact:** none on behaviour.

Note: `page.tsx` `addTicker` and `removeTicker` are both `async` functions returning void (measured), so they are assignable to the new prop types, and `tsc --noEmit` exits 0 for the whole frontend. `actuals.tokens` is chars/4 over the added and removed diff lines of the four files (13711 chars).

## Known Stubs

None.

## Threat Flags

None. T-05-07 mitigated: server detail is a React text child, `dangerouslySetInnerHTML` count is 0. T-05-SC: no package or backend changes.

## Deferred to later checks

- Real-browser flash alpha and fade timing, Tab focus ring visibility, and pinned Add form with more than ten tickers (plan 05-08 backstop and end-of-phase human check).

## Next Phase Readiness

Ready for 05-05. It must make `addTicker` and `removeTicker` in `page.tsx` return the server detail string on failure and pass `loading` to `Watchlist`.

## Self-Check: PASSED

- Files exist: globals.css, Watchlist.tsx, Sparkline.tsx, watchlist.test.tsx.
- Commits 1811b11, af09fbd, 011e53d are ancestors of HEAD; `git rev-list --count` from the recorded base is 3.
- `git ls-files .env` and `git ls-files NUL` return nothing.
