# Phase 6 — UI Review

**Audited:** 2026-11-23
**Baseline:** 06-UI-SPEC.md
**Screenshots:** not captured (code-only audit by instruction; no dev server probed)
**Interaction captures:** off (workflow.ui_interaction_capture is false); interaction findings are code-derived

---

## Pillar Scores

| Pillar | Score | Key Finding |
|--------|-------|-------------|
| 1. Copywriting | 4/4 | All declared strings match the contract verbatim |
| 2. Visuals | 2/4 | Collapsed rail at xl and collapsed-state layout not implemented |
| 3. Color | 3/4 | Tokens correct; Retry hover lacks transition, no accent leakage |
| 4. Typography | 3/4 | Sizes/weights in set; collapse toggle uppercase and error row sizing deviate slightly |
| 5. Spacing | 2/4 | Touch targets below 1024px missing on Collapse and Retry; error row has no vertical padding |
| 6. Experience Design | 3/4 | State coverage complete; focus ring missing on input and Send; collapsed panel wastes space |

**Overall: 17/24**

---

## Top 3 Priority Fixes

1. **Collapse does not shrink the panel (BLOCKER vs contract)** — at xl the wrapper in `frontend/app/page.tsx:140` stays `xl:w-80` and below xl stays `h-[360px]`, so a collapsed chat is a 320px empty column or a 360px mostly blank block, and the 40px `Chat` vertical rail never exists. Fix: lift `collapsed` state to the page (or use `data-collapsed`/`group` styling) so the wrapper becomes `xl:w-10 h-auto` collapsed, and render a rail button with visible text `Chat` in vertical writing mode.
2. **Missing focus ring on input and Send** — `ChatPanel.tsx:192` and `:197` have no `focus-visible:outline-2 focus-visible:outline-primary`, violating the contract ("never removed" ring on every control). Keyboard users lose focus visibility on the two main controls. Add the class to both.
3. **Touch targets below 1024px** — Collapse toggle (`:104-111`) and Retry (`:131-135`) lack `min-h-11 lg:min-h-8`; spec requires 44px for Collapse. Add it. Also add `px-4`-matched vertical padding (`py-1`) to the error row (`:171`) and `transition-colors` to Retry.

---

## Detailed Findings

### Pillar 1: Copywriting (4/4)
Verified in `ChatPanel.tsx`: `AI assistant` (:103), `Ask FinAlly...` (:191), `Loading chat...` (:125), `Thinking...` (:165), `No messages yet` (:142), empty body (:144), `Could not load earlier messages.` + `Retry` (:130-136), `Send` (:199), `Executed:`/`Failed:` format with `(error)` suffix (:33-34), Collapse/Expand with `Collapse chat`/`Expand chat` names (:106). Send errors flow from `err.message` verbatim. Minor: no generic labels. Not verified without running: that the backend 503 text contains `ANTHROPIC_AUTH_TOKEN`.

### Pillar 2: Visuals (2/4)
- WARNING/BLOCKER: collapsed rail (`xl:w-10`, vertical `Chat` label) absent; grep for "Chat" rail text finds none. Collapsing only sets `hidden` on `#chat-body` (:115).
- Wrapper at `page.tsx:140` is fixed `h-[360px]` below xl even when collapsed (spec: title bar only).
- Hierarchy otherwise fine: speaker labels, user message boxed, assistant plain, action lines colored and worded.
- Text-only controls, so no icon aria-label gap.
- Minor: `data-testid="chat-loading-history"` row is an extra status region beyond spec (harmless).

### Pillar 3: Color (3/4)
- `bg-submit` used only for Send; `text-up`/`text-down` only for action lines, error rows; `text-primary` outline for focus only; no accent yellow, no hardcoded hex in the component.
- Deviation: Retry hover uses `hover:text-down` but has no 150ms `transition-colors` (:134). User message uses `bg-bg` as specified.
- 60/30/10 distribution consistent with spec.

### Pillar 4: Typography (3/4)
- Sizes used: `text-xs`, `text-sm`, `text-base`; weight: only `font-semibold` (heading). Within the four-size/two-weight set.
- Deviation: speaker labels use `uppercase` without `tracking-wider` (spec only mandates uppercase and tracking for the title; acceptable). Collapse toggle is uppercase/tracking-wider whereas spec says visible text `Collapse`; rendering via CSS uppercase differs from stated copy, minor.
- Numerals in action lines not set in Geist Mono as spec states (":30-34" plain `text-xs`). WARNING.

### Pillar 5: Spacing (2/4)
- Gaps and padding on the 4px scale (`p-4`, `p-2`, `gap-2`, `px-2 py-1`, `space-y-2`); `space-y-0.5` on action list (2px) is off the scale (spec: xs 4px) at :26.
- Collapse toggle and Retry lack 44px touch height below 1024px; Retry is `h-8` fixed.
- Error row (:171) has `px-4` only, so text sits flush against the log border and the form.
- Send `h-8 min-h-11 lg:min-h-8` matches spec.

### Pillar 6: Experience Design (3/4)
- Covered: loading history, pending (`Thinking...`, read-only input, disabled Send, single flight guard at :76), empty, history error with Retry, send error preserving typed text, error cleared on keystroke/send, `onReply` after each success, reset reload via `resetKey` effect, auto-scroll to bottom, `maxLength` 2000, whitespace-only blocked.
- Gaps: no focus ring on input/Send (see fix 2); collapsed layout (fix 1); `fetchHistory` race: a stale in-flight history response after a quick Reset can overwrite newer state (no cancellation) and also clears an unrelated send error. Behavior after Reset while a reply is pending is unhandled (pending reply later appends messages to a cleared log). Test coverage (chat.test.tsx) was not re-run in this audit.
- Layout at page.tsx:118-143 follows the spec (flex column below xl, row at xl, chat last in DOM).

---

## Files Audited
- frontend/components/ChatPanel.tsx
- frontend/app/page.tsx (lines 85-147)
- .planning/phases/06-ai-chat/06-UI-SPEC.md
