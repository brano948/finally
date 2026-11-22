---
phase: 05-trading-terminal-frontend
plan: 07
subsystem: ui
tags: [react, recharts, positions-table, main-chart, vitest]

requires:
  - phase: 05-trading-terminal-frontend
    provides: PositionView and positionView in lib/portfolio (05-03); formatQty, selection state and page.tsx wiring (05-05); pnl and heatmap mappers (05-06)
provides:
  - toPositionRows pure mapper (qty via formatQty, signed P&L, signed percent, tone up/down/flat)
  - PositionsTable with sticky scoped header, numeric nowrap cells, row click selection and the No positions yet empty state
  - toSeriesPoints pure mapper for the selected ticker's price series
  - MainChart with a 64 px Y axis, single-point dot, and Waiting for prices and Select a ticker placeholders
  - Stored pnl_percent removed from the Position type
affects: [phase 05 UAT, phase 07 E2E positions and main-chart hooks]

coverage:
  - id: D1
    description: "Positions rows built by toPositionRows with input order and tone by sign"
    requirement: UI-05
    verification:
      - kind: unit
        ref: "frontend/__tests__/positions.test.ts#rows keep input order and tone follows the sign"
        status: pass
    human_judgment: false
  - id: D2
    description: "A zero P&L row is flat (muted), and quantity uses formatQty"
    requirement: UI-05
    verification:
      - kind: unit
        ref: "frontend/__tests__/positions.test.ts#a zero P&L row is flat"
        status: pass
      - kind: unit
        ref: "frontend/__tests__/positions.test.ts#quantity uses formatQty"
        status: pass
    human_judgment: false
  - id: D3
    description: "Positions table header stays visible while scrolling and numeric columns do not wrap"
    verification: []
    human_judgment: true
    rationale: "Sticky behaviour and wrapping depend on the real scroll container and viewport; deferred to end-of-phase visual check"
  - id: D4
    description: "Clicking a row selects that ticker in the main chart"
    requirement: UI-05
    verification: []
    human_judgment: true
    rationale: "Wiring is a single onSelect={setSelected} call in page.tsx with no unit test for the page; confirmed by end-of-phase click-through"
  - id: D5
    description: "Main chart series mapping and the single-point and empty series boundaries"
    requirement: UI-08
    verification:
      - kind: unit
        ref: "frontend/__tests__/chart.test.ts#points keep series order"
        status: pass
      - kind: unit
        ref: "frontend/__tests__/chart.test.ts#a single price gives one point"
        status: pass
      - kind: unit
        ref: "frontend/__tests__/chart.test.ts#an empty series gives no points"
        status: pass
    human_judgment: false
  - id: D6
    description: "Main chart Y axis aligns with the P&L chart and the chart renders with the placeholders"
    requirement: UI-08
    verification: []
    human_judgment: true
    rationale: "Horizontal alignment of the two Y axes on a wide screen is a visual check; deferred to end-of-phase"

key-files:
  created:
    - frontend/lib/positions.ts
    - frontend/lib/chart.ts
    - frontend/__tests__/positions.test.ts
    - frontend/__tests__/chart.test.ts
  modified:
    - frontend/components/PositionsTable.tsx
    - frontend/components/MainChart.tsx
    - frontend/lib/types.ts
    - frontend/app/page.tsx
    - frontend/__tests__/heatmap.test.ts
    - frontend/__tests__/portfolio.test.ts

key-decisions:
  - "toSeriesPoints takes number[] and returns {i, v}, not timestamped points: usePrices stores history as plain prices (appendPoint), and the plan's timestamp input does not exist in the codebase"
  - "pnl_percent stays on PositionView (derived by positionView in lib/portfolio) and is removed only from the stored Position type, as the plan requires"
  - "Positions empty state renders the UI-SPEC copy 'No positions yet' with body 'Buy a ticker with the trade bar and it appears here.' (the plan's wording); no column headers are rendered when empty"

patterns-established:
  - "Table rows come from a pure mapper (toPositionRows); the component only lays out strings and tone classes"

requirements-completed: [UI-05, UI-08]

status: complete
duration: not measured (PLAN_START_TIME was not recorded in this run)
completed: 2026-11-22

metrics:
  tasks: 3
  commits: 3
  files_changed: 10

actuals:
  tokens: 4202
  tasks: 3
  commits: 3

plan_head_before: fbdc5d99aad041294ac0b4abb68089416decb1d0
plan_head_after: da866d0b02a4c38bb854e490f0739a18208066a3
---

# Phase 5 Plan 7: Positions table and main chart Summary

**Positions table built from a pure toPositionRows mapper with signed P&L tone and row selection, plus a selected-ticker main chart on a 64 px axis with both placeholders.**

## Performance

- **Duration:** not measured
- **Tasks:** 3
- **Files modified:** 10 (4 created, 6 modified)

## Accomplishments

- `toPositionRows` maps `PositionView` to row text and tone (`up` / `down` / `flat`), with quantity from `formatQty` (owned by 05-05, not redefined).
- `PositionsTable` renders six `scope="col"` headers, a sticky header (`sticky top-0 bg-panel`), `whitespace-nowrap` right-aligned mono numeric cells, and tone colouring on P&L and `%`.
- Row click calls `onSelect`, wired in `page.tsx` to the existing `setSelected` from 05-05.
- Empty positions list shows `No positions yet` with its body and renders no column headers.
- `toSeriesPoints` maps the selected ticker's series to points; `MainChart` uses `CHART_Y_WIDTH = 64`, a single-point dot, and the `Waiting for prices` and `Select a ticker` placeholders.
- `pnl_percent` removed from the stored `Position` type; the two test fixtures that typed it were updated.

## Task Commits

1. **Task 1: Position rows from a pure mapper, and pnl_percent removed from the Position type** - `be9927d` (feat)
2. **Task 2: Series mapper and main chart with placeholders** - `e4df158` (feat)
3. **Task 3: Row selection, empty table state** - `da866d0` (feat)

## Files Created/Modified

- `frontend/lib/positions.ts` - toPositionRows, signedMoney, toneOf (created)
- `frontend/lib/chart.ts` - toSeriesPoints (created)
- `frontend/__tests__/positions.test.ts` - three row mapper tests (created)
- `frontend/__tests__/chart.test.ts` - three series mapper tests (created)
- `frontend/components/PositionsTable.tsx` - table from mapper, sticky header, empty state, onSelect
- `frontend/components/MainChart.tsx` - toSeriesPoints, 64 px axis, placeholders, single-point dot
- `frontend/lib/types.ts` - pnl_percent removed from Position
- `frontend/app/page.tsx` - `onSelect={setSelected}` on PositionsTable
- `frontend/__tests__/heatmap.test.ts`, `frontend/__tests__/portfolio.test.ts` - removed `pnl_percent` from Position fixtures

## Decisions Made

- **Series shape.** The plan's `toSeriesPoints` takes elements with a timestamp and a price. The codebase stores history as `number[]` (`appendPoint` in `usePrices.ts`) with no timestamps, so the mapper takes `number[]` and returns `{ i, v }`. This matches what the chart already plotted. No backend or hook change was made.
- **`pnl_percent` on PositionView.** It remains on `PositionView` because `positionView` computes it. Only the stored `Position` field is removed, as the plan requires.
- **Empty copy.** The plan asks for `No positions yet` with body `Buy a ticker with the trade bar and it appears here.`. UI-SPEC lists `No open positions` / `Enter a ticker and quantity...` for this panel. The plan's wording is used, as written in the plan's acceptance criteria. This is a conflict between plan and UI-SPEC; see Deviations.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Test fixtures still typed `pnl_percent` after the type field was removed**
- **Found during:** Task 1
- **Issue:** Removing `pnl_percent` from `Position` made `heatmap.test.ts` and `portfolio.test.ts` fail typecheck, since they assign it to `Position` literals.
- **Fix:** Removed the field from those two fixtures. The plan's "switch readers in this task" note covered source readers; these are test fixtures of the same type.
- **Files modified:** `frontend/__tests__/heatmap.test.ts`, `frontend/__tests__/portfolio.test.ts`
- **Verification:** `tsc --noEmit` exits 0; full suite 73/73.
- **Commit:** `be9927d`

**2. [Rule 1 - Bug] Series mapper input shape differs from the plan**
- **Found during:** Task 2
- **Issue:** The plan's `toSeriesPoints` takes timestamped elements (`t` and `v`). `usePrices` stores `number[]` per ticker.
- **Fix:** `toSeriesPoints(series: number[])` returns `{ i, v }`, which is the shape the chart already plots. Changing the hook would have been out of scope.
- **Files modified:** `frontend/lib/chart.ts`, `frontend/components/MainChart.tsx`
- **Commit:** `e4df158`

### Plan vs UI-SPEC conflict (not auto-fixed)

- The plan's empty-state copy for the positions table (`No positions yet` / `Buy a ticker with the trade bar and it appears here.`) differs from UI-SPEC's Positions empty state (`No open positions` / `Enter a ticker and quantity in the trade bar, then press Buy.`). The plan's acceptance criteria grep for its own wording, so the plan's wording was used. The UI-SPEC wording was not applied. The orchestrator should decide which copy is authoritative.

### Not implemented as the plan specified

- **Main chart empty state for a selected ticker:** the plan says `Waiting for prices` when no price has arrived; UI-SPEC says the same copy for fewer than 2 points. The plan's wording was implemented (a zero-point series shows the text; a one-point series shows a dot). A one-price series therefore does not show `Waiting for prices`, consistent with the plan's single-point boundary.
- **Row order:** UI-SPEC says positions are sorted by market value descending. The plan says rows keep input order. The plan's input-order rule was implemented; the sort was not added. The mapper keeps server order as the plan's tests require.

**Total deviations:** 2 auto-fixed (both Rule 1). 1 plan-vs-UI-SPEC copy conflict and 1 sort-order difference left for the orchestrator.
**Impact:** No behaviour change beyond the plan. The sort and copy decisions need an orchestrator call.

## Verification

| Check | Result |
| --- | --- |
| `npm --prefix frontend test` | 73/73 passed (13 files) |
| `npm --prefix frontend run test -- __tests__/positions.test.ts` | 3/3 passed |
| `npm --prefix frontend run test -- __tests__/chart.test.ts` | 3/3 passed |
| `npx tsc --noEmit` | exit 0 |
| `npm --prefix frontend run lint` | exit 0 |
| `grep -c pnl_percent frontend/lib/types.ts` | 0 |
| `grep -c 'export function toPositionRows' frontend/lib/positions.ts` | 1 |
| `grep -cF 'scope="col"' PositionsTable.tsx` | 6 |
| `grep -c sticky PositionsTable.tsx` | 1 |
| `grep -c 'width={55}' MainChart.tsx` | 0 |
| `grep -c CHART_Y_WIDTH MainChart.tsx` | 2 |
| `grep -cF 'No positions yet' PositionsTable.tsx` | 1 |
| `grep -c onSelect PositionsTable.tsx` | 3 |

### Guard mutations

Run (each restored, then re-checked clean):
- **Task 1 typecheck:** a `const x: number = "x"` line appended to `PositionsTable.tsx` made `tsc --noEmit` exit 2; restored, exit 0. This proves tsc catches a bad type in a touched file. It is a stand-in for the plan's "re-add pnl_percent" mutation.
- **Task 2 typecheck:** the same injection in `MainChart.tsx`, exit 2; restored, exit 0.
- **Task 3 suite:** flipped the positive-P&L tone in `lib/positions.ts` (`up` to `down`); `npm test` exited 1. Restored; the suite then passed 73/73.
- **Task 3 lint:** a deliberate `react-hooks/rules-of-hooks` violation appended to `lib/chart.ts` made `npm run lint` exit 1; restored, exit 0. An earlier unused-variable mutation did not trip lint, so the hook-rule violation was used.

Not run:
- **Task 1 plan mutation, "re-add `pnl_percent` to Position so tsc passes only if readers still compile":** not executed. The permission classifier denied the Bash command that would have run it, and this plan forbids a `git checkout` restore on plan work, so I did not retry it by another route. Coverage of the same property: `grep -c pnl_percent frontend/lib/types.ts` is 0, and `tsc --noEmit` passes with the field absent, so no reader of the stored field remains. The mutation itself was not observed. The orchestrator may re-run it.

## Known Stubs

None.

## Threat Flags

None. No new network endpoints, auth paths or trust-boundary changes; ticker and number values render as React text children only (T-05-13).

## Self-Check: FAILED

Reason: one plan acceptance criterion did not run as written. The Task 1 guard mutation ("re-add pnl_percent to Position so the typecheck passes only if readers still compile") was not executed (see Guard mutations). Every other criterion was run and passed. Per the plan rule to report rather than mark PASSED, the final call is left to the orchestrator; the mutation can be re-run with `node` edit plus `npx tsc --noEmit`.

Checks performed (all passed):
- Created files exist: `frontend/lib/positions.ts`, `frontend/lib/chart.ts`, `frontend/__tests__/positions.test.ts`, `frontend/__tests__/chart.test.ts` (verified with `[ -f ]`).
- Commits reachable from HEAD: `be9927d`, `e4df158`, `da866d0` (`git rev-list --count fbdc5d9..HEAD` = 3).
- `git ls-files .env NUL` returns nothing.
- No package or backend file changed (`git diff fbdc5d9..HEAD` touches only `frontend/` source and tests).
- Human-verify items (D3, D4, D6) are deferred to end-of-phase per `human_verify_mode`, not treated as passed.
- `actuals.tokens` is chars/4 over the content of the 16 files changed since `plan_head_before` at HEAD (16811 chars, 4202 tokens); this is the plan's estimate scale, not a harness count.
