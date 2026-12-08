---
phase: 06-ai-chat
plan: 06
subsystem: ui
tags: [react, nextjs, vitest, layout, chat]

requires:
  - phase: 06-ai-chat
    provides: "ChatPanel with props resetKey and onReply (plan 06-05)"
  - phase: 05-trading-terminal-frontend
    provides: "page.tsx dashboard grid, reset handler, refresh"
provides:
  - "ChatPanel mounted in the page: xl docked column, stacked 360 px block below xl"
  - "resetKey state incremented on Reset; onReply wired to refresh"
  - "Dev-only experimental.proxyTimeout 180000 in next.config.ts"
affects: [phase 7 E2E]

actuals:
  tokens: 5000
  tasks: 2
  commits: 3

tech-stack:
  added: []
  patterns:
    - "Phase 5 main grid kept verbatim; a new flex wrapper holds main and the chat as siblings"

key-files:
  created: []
  modified:
    - frontend/app/page.tsx
    - frontend/app/layout.tsx
    - frontend/__tests__/layout.test.tsx
    - frontend/__tests__/dashboard-errors.test.tsx
    - frontend/next.config.ts

key-decisions:
  - "Chat is a sibling of main inside a flex wrapper (column below xl, row at xl), so main keeps lg:grid-cols-[minmax(320px,380px)_1fr] verbatim"
  - "Body viewport lock moves from lg to xl, matching UI-SPEC"

requirements-completed: [UI-13, UI-14]

plan_head_before: ccd41cc1f1fe88483f243d2d3829ec564491e5b0
plan_head_after: fca55c0a85bc682181cebe58265f4007b0193bfe
commits: 3
duration: 20 min
completed: 2026-11-23
status: complete
---

# Phase 6 Plan 06: Page Wiring Summary

**ChatPanel docked beside the Phase 5 dashboard at xl and stacked last below it, with resetKey on Reset, refresh after a reply, and a dev-only 180 s proxy timeout.**

## Tasks

| Task | Commit | Notes |
|------|--------|-------|
| 1 (tracer) page wiring and layout test | 4d49b0a | page.tsx, layout.tsx, layout.test.tsx |
| 2 dev proxyTimeout | 938910e | next.config.ts: `experimental: { proxyTimeout: 180000 }` in the dev branch only; option confirmed at config-schema.js line 338 |
| Rule 3 fix | fca55c0 | dashboard-errors.test.tsx mock |

Tracer gate: auto mode off, human_verify_mode end-of-phase, `<verify>` automated-only; the layout test and tsc passed before expansion.

## Gate results (final run, in order)

| Gate | Exit |
|------|------|
| `npm --prefix frontend test` | 0 (16 files, 94 tests) |
| `npm --prefix frontend run lint` | 0 |
| `(cd frontend && npx tsc --noEmit)` | 0 |
| `npm --prefix frontend run build` | 0 |
| `git diff --quiet -- frontend/package.json frontend/package-lock.json backend` | 0 |

The first test run, after Task 1 and Task 2, exited 1 with 6 failures; see deviation 7.

## Deviations from Plan

**1. Viewport lock.** `frontend/app/layout.tsx` body `lg:overflow-hidden` changed to `xl:overflow-hidden`; `overflow-y-auto` and everything else unchanged. Reason: UI-SPEC moves the no-scroll rule to xl because the stacked chat must scroll between 1024 and 1279 px. (Orchestrator decision.)

**2. Layout test titles.** TradeBar has no h2, so the expected level-2 order is Watchlist, Chart - AAPL, Portfolio heatmap, Portfolio value, Positions, AI assistant. The trade-bar-after-Positions DOM check is kept; no heading was added to TradeBar. (Orchestrator decision.)

**3. Layout mechanism.** The existing test requires `lg:grid-cols-[minmax(320px,380px)_1fr]` on main, which the plan's flex-main idea would drop. Chosen: main stays the Phase 5 grid with that class string present verbatim. A new wrapper `div` (`flex flex-1 flex-col xl:min-h-0 xl:flex-row`) contains main and a chat wrapper (`h-[360px] shrink-0 p-1 xl:h-auto xl:w-80 xl:shrink-0`) holding ChatPanel as the last element. main gained `max-xl:min-h-[720px] xl:min-w-0` so below xl it keeps the 720 px Phase 5 floor and the page scrolls to the chat; at xl it can shrink beside the dock. The plan's 40 px collapsed rail (`xl:w-10`) is not implemented: ChatPanel is not editable in this plan and the wrapper width is fixed, so the collapsed state at xl is the title bar inside a 320 px column.

**4. Reset test added.** layout.test.tsx already renders Home with the api mocked, so "reset changes resetKey and reloads chat history" was added. `chatHistory` and `reset` are `vi.fn` in the mock; the test clicks Reset portfolio with `fireEvent` (`@testing-library/user-event` is not installed and packages cannot change) and expects chatHistory called twice and reset once.

**5. resetKey grep count.** The acceptance grep `grep -c 'resetKey' frontend/app/page.tsx` returns 2, not the 3 or more expected, because the setter is spelled `setResetKey`. A case-insensitive count is 3. State, increment and prop wiring are all present. Accepted by the orchestrator.

**6. page.tsx edit style.** The wrapper `div` and the chat wrapper were inserted without re-indenting the existing `main` subtree, to keep the Phase 5 diff minimal.

**7. [Rule 3 - Blocking] dashboard-errors.test.tsx mock.** Mounting ChatPanel in Home makes it call `api.chatHistory()`; `frontend/__tests__/dashboard-errors.test.tsx` mocks `@/lib/api` without it, so 6 tests failed with `api.chatHistory is not a function`. This file was outside the plan's file list. After orchestrator approval, two lines were added: `chatHistory: vi.fn(),` in the hoisted api object and `api.chatHistory.mockReset().mockResolvedValue([]);` in `beforeEach`. Commit fca55c0.

## Known Stubs

None.

## Threat Flags

None. The proxy timeout is dev-only and sits inside the development branch.

## Human checks deferred to end-of-phase

- At 1280 px the chat docks on the right; at 1024 px it stacks last and the page scrolls.
- With the backend running, a chat reply taking longer than 30 s through the dev server is not cut off.
