---
phase: 05-trading-terminal-frontend
plan: 06
subsystem: ui
tags: [react, recharts, treemap, line-chart, vitest]

requires:
  - phase: 05-trading-terminal-frontend
    provides: PositionView, weights and pnlFill in lib/portfolio (plan 05-03); page.tsx passing PositionView list and snapshots, full-replace history refresh (plan 05-05)
provides:
  - toHeatCells pure mapper (size floored at 0.01, weight to one decimal, fill from lib/portfolio pnlFill)
  - Heatmap treemap with 12 px / 600 label shown only above 56 x 32 px, weight tooltip and UI-SPEC empty state
  - toPnlPoints and showDots pure helpers
  - PnlChart with 64 px whole-dollar axis, dashed Start $10,000 reference line (extendDomain), dots under 3 points and empty state
affects: [05-07, 05-08]

actuals:
  tokens: 5200
  tasks: 3
  commits: 2

plan_head_before: 034a4bf493b96da509c01b5fd91f159042a8c1d6
plan_head_after: 19bfa91e60427678992113eb72c0117c3f5e929d

tech-stack:
  added: []
  patterns:
    - "Chart data shaping lives in pure modules (lib/heatmap.ts, lib/pnl.ts) tested without rendering Recharts"
    - "Recharts data types that must be indexable are declared as type aliases, not interfaces"

key-files:
  created:
    - frontend/lib/heatmap.ts
    - frontend/lib/pnl.ts
    - frontend/__tests__/heatmap.test.ts
    - frontend/__tests__/pnl.test.ts
  modified:
    - frontend/components/Heatmap.tsx
    - frontend/components/PnlChart.tsx

key-decisions:
  - "HeatCell is a type alias because Recharts TreemapDataType needs an index signature that interfaces lack"
  - "Start $10,000 label uses position insideLeft: Recharts 3.11 has no 'start' label position"
  - "Heatmap tooltip is a custom content component reading the treemap node payload (name, size, weight, pnl)"

requirements-completed: [UI-06, UI-07]

duration: 9min
completed: 2026-11-22
status: complete

coverage:
  - id: D1
    description: "Heatmap treemap sized by market value, coloured by pnlFill from lib/portfolio, weight to one decimal, size floor 0.01"
    requirement: "UI-06"
    verification:
      - kind: unit
        ref: "frontend/__tests__/heatmap.test.ts (4 tests)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Heatmap label thresholds (56 x 32 px), tooltip layout and one-position fill in a real browser"
    requirement: "UI-06"
    verification: []
    human_judgment: true
    rationale: "Treemap geometry and label legibility need a real browser; ResponsiveContainer is not rendered in jsdom"
  - id: D3
    description: "P&L points in server order, dot rule under 3 points"
    requirement: "UI-07"
    verification:
      - kind: unit
        ref: "frontend/__tests__/pnl.test.ts (4 tests)"
        status: pass
    human_judgment: false
  - id: D4
    description: "P&L chart axis width 64, whole-dollar ticks, Start $10,000 reference line staying in the domain, empty states"
    requirement: "UI-07"
    verification:
      - kind: other
        ref: "grep acceptance criteria on PnlChart.tsx and Heatmap.tsx (copy, width, ifOverflow, data-points)"
        status: pass
    human_judgment: true
    rationale: "Axis rendering and the reference line label visibility with all values above or below 10,000 need a browser check"
---

# Phase 5 Plan 06: Heatmap and P&L Chart Summary

**Heatmap and P&L chart now draw from pure mappers (toHeatCells, toPnlPoints) with the lib/portfolio colour and weight, a Start $10,000 reference line, a 64 px whole-dollar axis and UI-SPEC empty states.**

## Performance

- **Duration:** 9 min
- **Tasks:** 3 (2 produced commits; Task 3 needed no edits)
- **Files:** 4 created, 2 modified

## Accomplishments

- Task 1 (tracer): `lib/heatmap.ts` `toHeatCells`; `Heatmap.tsx` lost its local `pnlFill` and uses `LABEL_MIN_WIDTH` 56 / `LABEL_MIN_HEIGHT` 32, 12 px weight-600 label, a custom tooltip (ticker, value, weight, P&L) and the empty state `No positions yet` plus body. Commit `c9bc6a0`.
- Task 2: `lib/pnl.ts` `toPnlPoints` and `showDots`; `PnlChart.tsx` with `width={64}`, `wholeDollars` tick formatter and tooltip value, dashed reference line with `ifOverflow="extendDomain"`, dots `{r: 3}` under 3 points, empty state `No history yet` with `data-points` 0. Commit `19bfa91`.
- Task 3: confirmation only. Both empty states were already written in Tasks 1 and 2, so no edit and no commit; the full suite, lint and tsc were run and pass (67 tests in 11 files, up from 59 in 9).

## Task Commits

1. Task 1: `c9bc6a0` feat(05-06): heatmap cells from toHeatCells with lib/portfolio colour and weight
2. Task 2: `19bfa91` feat(05-06): P&L points mapper, start reference line, dot rule and whole-dollar axis
3. Task 3: no commit (verification only)

## Verification Results

- `npm --prefix frontend test`: 11 files, 67 tests pass. `npx tsc --noEmit`: exit 0. `npm run lint`: exit 0.
- Task 1 grep criteria: `function pnlFill` in Heatmap.tsx 0; `width > 50` 0; `fontSize={13}` 0; `LABEL_MIN_WIDTH` 2; 4 tests.
- Task 2 grep criteria: `width={60}` 0; `width={64}` 1; `dot={false}` 0; `ifOverflow` 1; `Start $10,000` 1; `No history yet` 1; 4 tests.
- Task 3 grep criteria: `No positions yet` 1; body copy 1; `data-points` 1.
- GUARD MUTATIONS run, each restored afterwards:
  - mapper broken (size floor replaced by 0): suite fails, 1 test failed.
  - `No positions yet` removed: count 0.
  - `data-points` attribute removed: count 0.
  - passing a number to `toHeatCells` and `const x: number = "a"` in a throwaway file: tsc exit 2.
  - lint: a first type-error mutation did not fail lint (ESLint is not type-aware, so tsc catches type errors); a mutation with `any` and an unused variable made lint exit 1.
  - Not run: restoring local `pnlFill` in Heatmap.tsx (Task 1 first criterion); the equivalent `function pnlFill` count was measured as 0 only.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] HeatCell declared as a type alias**
- **Found during:** Task 1 (tsc)
- **Issue:** An interface `HeatCell` was not assignable to Recharts `TreemapDataType` (missing index signature), tsc exit 2.
- **Fix:** Declared `HeatCell` as a type alias in `frontend/lib/heatmap.ts`, with a docstring explaining why.
- **Commit:** `c9bc6a0`

**2. [Rule 1 - Bug] Reference line label position**
- **Found during:** Task 2 (tsc)
- **Issue:** The plan says label position `start`, which is not a valid `LabelPosition` in Recharts 3.11.
- **Fix:** Used `insideLeft`, the closest valid position (left edge of the plot, inside the line).
- **Commit:** `19bfa91`

**3. [Rule 2 - Missing] Tooltip whole-dollar formatter**
- **Found during:** Task 2
- **Issue:** The plan requires the tooltip to show the whole-dollar value; the existing Tooltip printed the raw number.
- **Fix:** Added a `formatter` using the same `wholeDollars` helper as the axis.
- **Commit:** `19bfa91`

**Total deviations:** 3 auto-fixed. **Impact:** none on scope; no new packages.

## Issues Encountered

- Tooltip payload shape for the treemap was confirmed from `recharts/es6/chart/Treemap.js` (payload is the spread node, so `pnl`, `fill` and `weight` are present). It is not exercised by an automated test because `ResponsiveContainer` is not rendered in jsdom.

## Known Stubs

None.

## Threat Flags

None. Ticker text is rendered only as React text children (T-05-11). No package changes (T-05-SC): `git diff 034a4bf HEAD -- frontend/package.json frontend/package-lock.json` is empty.

## Deferred to End-of-Phase Human Check

- Treemap fills the panel with one position; labels appear only in cells over 56 x 32 px; tooltip weight shows one decimal.
- Start $10,000 label stays visible when all values are above 10,000; axis reads whole dollars; dots visible below 3 points.
- Empty states visible with no positions and no snapshots.
- The UI-06 edge item in `.edge-coverage.json` is left unresolved as the plan states; it was not dismissed.

## Next Phase Readiness

Ready for 05-07.

## Self-Check: PASSED

- Files exist: heatmap.ts, pnl.ts, both test files, Heatmap.tsx, PnlChart.tsx.
- Commits `c9bc6a0` and `19bfa91` are ancestors of HEAD; `git rev-list --count 034a4bf..HEAD` was 2 before this SUMMARY.
