---
phase: 06-ai-chat
plan: 05
subsystem: ui
tags: [react, nextjs, vitest, chat, tailwind]

requires:
  - phase: 06-ai-chat
    provides: "GET and POST /api/chat with executed and failed action shapes (plans 06-01 to 06-04)"
  - phase: 05-trading-terminal-frontend
    provides: "lib/api.ts errorMessage (503 detail passes through), Panel title styling, colour tokens"
provides:
  - "ChatPanel component with props resetKey and onReply, rewritten in place from the scaffold"
  - "Vitest suite frontend/__tests__/chat.test.tsx (12 tests, api module mocked)"
affects: [06-06 page wiring, phase 7 E2E]

actuals:
  tokens: 9000
  tasks: 2
  commits: 2

tech-stack:
  added: []
  patterns:
    - "Mount and resetKey history load through one useCallback fetch used as the effect body, so no setState runs synchronously in the effect"
    - "Collapse via the hidden attribute so the log stays mounted and keeps its messages"

key-files:
  created: [frontend/__tests__/chat.test.tsx]
  modified: [frontend/components/ChatPanel.tsx]

key-decisions:
  - "Retry sets loading state in its own handler and calls the shared fetch; the effect only calls the fetch, which satisfies react-hooks/set-state-in-effect without a first-render ref"
  - "The user message is appended together with the assistant reply on success only, so a failed send leaves the log unchanged and the typed text in the input"

requirements-completed: [UI-13, UI-14]

plan_head_before: 708aca59bd3eba897e66e8289bb59ef7a0366488
plan_head_after: f5c5e82ccc3922c860d05d44c97ea8ace630fb9d
commits: 2
duration: 8 min
completed: 2026-11-23
status: complete

coverage:
  - id: D1
    description: "History loads on mount, renders oldest first with speaker labels, with loading, error-with-Retry and empty states"
    requirement: UI-13
    verification:
      - kind: unit
        ref: "frontend/__tests__/chat.test.tsx#stored history renders oldest first with speaker labels and executed and failed lines"
        status: pass
    human_judgment: false
  - id: D2
    description: "Single-flight send with Thinking row, read-only input, executed and failed action lines and one onReply per reply"
    requirement: UI-13
    verification:
      - kind: unit
        ref: "frontend/__tests__/chat.test.tsx#while a reply is pending the loading row shows"
        status: pass
    human_judgment: false
  - id: D3
    description: "Missing-token 503 detail shows verbatim in the chat-error alert and the rest of the panel keeps working"
    requirement: UI-14
    verification:
      - kind: unit
        ref: "frontend/__tests__/chat.test.tsx#a rejected chat shows the token-naming detail verbatim"
        status: pass
    human_judgment: false
  - id: D4
    description: "Collapse toggle and resetKey reload"
    requirement: UI-13
    verification:
      - kind: unit
        ref: "frontend/__tests__/chat.test.tsx#collapse hides the body but keeps the messages mounted"
        status: pass
    human_judgment: false
  - id: D5
    description: "Visual layout: dock at 1280px, stacking below, collapse rail"
    requirement: UI-13
    human_judgment: true
    rationale: "Layout is wired by plan 06-06; plan defers the visual check to end-of-phase"
---

# Phase 6 Plan 05: Chat Panel Summary

**ChatPanel rewritten from the scaffold: history on mount and on resetKey change, single-flight send, inline executed and failed action lines, a verbatim error region for the missing-token 503, and a collapse toggle, proven by 12 mocked-api Vitest tests.**

## Accomplishments

- Task 1 (tracer): history load, send, reply append, `onReply` once, executed and failed trade lines keyed by index. Verified end to end before expanding.
- Task 2: history error with Retry, `Loading chat...`, empty state, read-only input and disabled Send while pending, error alert cleared on send and on typing, collapse toggle with `aria-expanded` and `aria-controls="chat-body"`, resetKey reload.
- Model text is rendered only as React text children; the component source has zero `dangerouslySetInnerHTML` (T-6-14). A second submit while pending is a no-op (T-6-15).

## Task Commits

1. Task 1: `f085f5e` feat(06-05): chat panel with history, send and inline trade actions
2. Task 2: `f5c5e82` feat(06-05): chat panel error region, history retry, collapse and reset reload

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] History effect tripped react-hooks/set-state-in-effect**
- **Found during:** Task 2 (lint)
- **Issue:** the first version of `loadHistory` set state synchronously inside the effect body, and the project lint rule rejected it (exit 1).
- **Fix:** split into a `useCallback` fetch used as the effect and a separate `retryHistory` handler that sets the loading state before calling it. A `resetKey` change refetches without a first-render ref; the mount load is not doubled.
- **Files modified:** frontend/components/ChatPanel.tsx
- **Commit:** f5c5e82

**2. [Rule 2 - Missing critical] Send touch target**
- **Found during:** Task 2 review against 06-UI-SPEC
- **Fix:** added `min-h-11 lg:min-h-8` to Send as the spec requires.
- **Commit:** f5c5e82

**Total deviations:** 2 auto-fixed. **Impact:** none on scope; same two files.

## Notes

- On a `resetKey` change the history shows no `Loading chat...` row; the old messages stay until the new list arrives, then the empty state appears. The plan does not require a loading row there.
- A failing history reload keeps already loaded messages visible beside the Retry alert, as the plan requires.
- Not covered by unit tests: focus-ring and hover styling, the 1280px dock and stacked layout, and the collapsed `Chat` rail from UI-SPEC. The rail is not implemented here because the dock layout belongs to plan 06-06 and the plan text only asks for the Collapse and Expand toggle. The plan defers visual checks to end-of-phase.

## Known Stubs

None.

## Threat Flags

None.

## Verification

- `npm --prefix frontend run test -- __tests__/chat.test.tsx`: 12 passed.
- `npx tsc --noEmit` in frontend: exit 0. `npm --prefix frontend run lint`: exit 0.
- Task 2 grep gates: tests 12 (>=9), `role="alert"` 2, `aria-controls="chat-body"` 1, `readOnly` 1, `No messages yet` 1, empty catch 0, `dangerouslySetInnerHTML` 0, `chat-panel` 1, `aria-label="chat message"` 1.
- `git diff HEAD` on frontend/package.json, frontend/package-lock.json and backend/ is empty.
- `git ls-files .env` and `git ls-files NUL` return nothing.

## Self-Check: PASSED
