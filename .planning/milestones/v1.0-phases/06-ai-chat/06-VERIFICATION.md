---
phase: 06-ai-chat
verified: 2026-11-23T10:00:00Z
status: human_needed
score: 5/5 must-haves verified
covered_files:
  - .planning/phases/06-ai-chat/06-01-PLAN.md
  - .planning/phases/06-ai-chat/06-01-SUMMARY.md
  - .planning/phases/06-ai-chat/06-02-PLAN.md
  - .planning/phases/06-ai-chat/06-02-SUMMARY.md
  - .planning/phases/06-ai-chat/06-03-PLAN.md
  - .planning/phases/06-ai-chat/06-03-SUMMARY.md
  - .planning/phases/06-ai-chat/06-04-PLAN.md
  - .planning/phases/06-ai-chat/06-04-SUMMARY.md
  - .planning/phases/06-ai-chat/06-05-PLAN.md
  - .planning/phases/06-ai-chat/06-05-SUMMARY.md
  - .planning/phases/06-ai-chat/06-06-PLAN.md
  - .planning/phases/06-ai-chat/06-06-SUMMARY.md
  - backend/app/llm/client.py
  - backend/app/llm/mock.py
  - backend/app/llm/schema.py
  - backend/app/routes/chat.py
  - backend/app/services/chat.py
  - frontend/app/page.tsx
  - frontend/components/ChatPanel.tsx
  - frontend/next.config.ts
covered_digest: "v4:sha256:fcba08f2dd010eb7b3b40235d10a87eb2fbb7802f28af867cf71fec001e4333b"
behavior_unverified: 3
overrides_applied: 0
behavior_unverified_items:
  - truth: "SC2: the panel docks beside the dashboard at 1280px and stacks below 1024px"
    test: "Open the app at 1280px and at <1024px wide"
    expected: "Chat is a 320px column at the right at xl; it stacks below the dashboard (360px high) below xl"
    why_human: "Only class strings are asserted in layout.test.tsx; jsdom does no layout"
  - truth: "SC2: collapse and expand shrink the panel"
    test: "Click Collapse at xl and below xl"
    expected: "Panel gives its space back (UI-SPEC 40px rail at xl, title bar only below)"
    why_human: "Collapse only sets `hidden` on #chat-body; wrapper stays xl:w-80 / h-[360px]; the 40px rail was not built (06-UI-REVIEW fix 1)"
  - truth: "SC4: a real reply slower than 30s survives the dev proxy"
    test: "In `npm run dev`, send a chat whose gateway call takes more than 30s"
    expected: "The reply arrives; no proxy timeout (`experimental.proxyTimeout: 180000`)"
    why_human: "Needs a slow gateway and the Next dev server; observed live latency was only 2-3s"
human_verification:
  - test: "Chat docking at 1280px and stacking below 1024px"
    expected: "See behavior_unverified_items"
    why_human: "Visual layout"
  - test: "Collapse/expand reclaims space; collapsed rail"
    expected: "Collapsed chat becomes a rail or title bar, not an empty 320px column or 360px block"
    why_human: "Visual layout; known deviation from UI-SPEC"
  - test: "Reply taking more than 30s through the dev proxy"
    expected: "Reply is delivered"
    why_human: "Needs slow gateway and dev server"
audit_acknowledged:
  milestone: v1.0
  at: 2026-12-08
  status: human_needed
---

# Phase 6: AI Chat Verification Report

**Phase Goal:** A user can talk to FinAlly, which analyzes the portfolio and executes trades and watchlist changes on request, first in deterministic mock mode and then against the real gateway.
**Verified:** 2026-11-23
**Status:** human_needed
**Re-verification:** No, initial verification

## Gate Runs

| Gate | Command | Result |
|------|---------|--------|
| Backend tests | `uv run --extra dev pytest -q` | 440 passed |
| Backend lint | `uv run --extra dev ruff check app/ tests/` | All checks passed |
| Frontend tests | `npm test` | 94 passed (16 files) |
| Typecheck | `npx tsc --noEmit` | exit 0, no output |

## Observable Truths

| # | Truth (ROADMAP SC) | Status | Evidence |
|---|---|---|---|
| 1 | Mock mode: "buy" buys 1 AAPL (wins over "add"), "add pypl" adds PYPL, "address" does not, else fixed reply; actions inline, cash/positions/watchlist update | VERIFIED | `llm/mock.py`: `"buy" in lower()` first, then `\badd\s+([A-Z][A-Z.\-]{0,4})\b` with IGNORECASE and ASCII, else FIXED_REPLY. `test_mock_reply.py` covers buy-wins-over-add, case, uppercasing, "address" and the Kelvin sign. `services/chat.run_actions` calls the shared `execute_trade`, `add_ticker` and `remove_ticker`. `ChatPanel.ActionLines` renders `data-testid="chat-action"` lines. `page.tsx:141` passes `onReply={refresh}`, which reloads the watchlist, portfolio and history after each reply. `test_chat_api::test_post_mock_buy_executes_and_returns_actions` passes. |
| 2 | Refresh reloads history from `GET /api/chat`; panel docks, collapses, expands; loading indicator while pending | VERIFIED for function; layout and collapse sizing human-only | `routes/chat.py` GET returns `list_history` (oldest first, actions parsed). `ChatPanel` `fetchHistory` runs on mount and on `resetKey`. A "Thinking..." status shows while `pending`. Collapse toggles `hidden` on `#chat-body` and has a test. Docked at xl (`xl:w-80`) and stacked below (`h-[360px]`), asserted by class only. Collapse does not shrink the wrapper and the 40px rail is absent (see human items). |
| 3 | A failed action shows inline with error text and does not fail the reply; others still run; a malformed reply that fails after one retry gives 503 `chat_unavailable` and executes nothing | VERIFIED | `attempt()` converts `AppError` to `{status: failed, error: detail}`. `test_chat_service` covers a failed trade not stopping an earlier trade, a duplicate add failing while a later add runs, and a missing remove failing. `ask()` ends with `AppError("chat_unavailable")` after the chain. `json_text` retries once, so `test_all_strategies_malformed_gives_503_after_four_requests` passes. `get_reply` runs before `run_actions` and `store`, so a failed reply stores nothing. `test_configured_gateway_failure_stores_nothing` passes. |
| 4 | Real gateway: data-driven answer, "buy 2 MSFT" via the shared trade service, log names the winning strategy, auth failure gives 503 immediately without trying other strategies | VERIFIED (code and unit tests); live run from 06-04 SUMMARY, not re-run | `client.ask` tries native (`messages.parse`), then `forced_tool`, then `json_text`, and logs `LLM reply via strategy %s`. `AuthenticationError` and `PermissionDeniedError` raise `chat_unavailable` at once and bypass the advance list. Non-advancing `APIError` also stops. Tests: 401 and 403 stop after one request, and the winner is logged once. `build_context` supplies the portfolio and watchlist, and `recent_history` supplies the last 20 messages. The 06-04 summary records a live native-strategy reply in 2-3s, a live "buy 2 MSFT", and a bad token giving 503 after one request. I did not re-run the live checks because I do not read `.env`. |
| 5 | No `ANTHROPIC_AUTH_TOKEN` and no `LLM_MOCK`: app starts, panel shows an error naming the token, trading and watchlist still work | VERIFIED | `check_configured()` raises 503 `chat_unavailable` with "missing ANTHROPIC_AUTH_TOKEN, ..." and never echoes values. `test_missing_token_returns_503_and_changes_nothing`, `test_detail_names_missing_variables_without_echoing_values` and `test_health_and_trade_work_without_a_token` pass. `api.errorMessage` passes `detail` through for a 503. `chat.test.tsx` "a rejected chat shows the token-naming detail verbatim" passes. |

**Score:** 5/5 truths verified in code and tests. Layout items in SC2 remain human-only.

## Requirements Coverage

| Requirement | Status | Evidence |
|---|---|---|
| UI-13 | SATISFIED, with a UI-SPEC deviation | Docked collapsible panel, input, history on load, loading indicator, inline executed and failed lines. The collapse state does not shrink the layout (human item). |
| UI-14 | SATISFIED | Token-naming error shown, and the rest of the app works (tests above). |
| CHAT-01 | SATISFIED | `POST /api/chat` returns `{message, actions}`. |
| CHAT-02 | SATISFIED | `GET /api/chat` is ordered by `created_at, rowid`. |
| CHAT-03 | SATISFIED | `build_context` carries portfolio and watchlist; 20-message history; new message. |
| CHAT-04 | SATISFIED | Each trade is attempted alone through `execute_trade` at the cache price. `TradeIn` has no price field. |
| CHAT-05 | SATISFIED | Duplicate add and missing remove are reported `failed` by the shared watchlist service. |
| CHAT-06 | SATISFIED | `store()` writes the user row (actions NULL) and the assistant row (actions JSON). |
| CHAT-07 | SATISFIED | See SC1. |
| LLM-01 to LLM-05, TEST-04 | SATISFIED | The chain, auth short-circuit, explicit token and base URL, env-driven model, and tests (440 pass). Live observation is in the 06-04 summary. |
| CHAT-08 | Phase 3 | `reset.CLEARED` includes `chat_messages`. |

No orphaned requirements.

## Key Links

| From | To | Status |
|---|---|---|
| `main.py` | `chat.router` and `app.state.chat_lock` | WIRED (lines 50, 55) |
| `routes/chat.py` | `services.chat.handle` and `list_history` | WIRED |
| `services/chat.py` | `execute_trade`, `add_ticker`, `remove_ticker`, `ask` | WIRED |
| `page.tsx` | `ChatPanel resetKey onReply` | WIRED (line 141) |
| `ChatPanel` | `api.chat` and `api.chatHistory` | WIRED |
| `next.config.ts` | dev rewrite plus `proxyTimeout: 180000` | WIRED (dev only) |

## Advisory Findings Still Open (06-REVIEW-DISPOSITION: 10 open, none triaged)

I checked these against the code. None contradicts a ROADMAP success criterion as written, so they are warnings, not gaps.

- **WR-01** is confirmed. `post_reset` in `routes/portfolio.py` does not take `chat_lock`, so an in-flight chat turn can write rows after a reset.
- **WR-02** is confirmed and reproduced. `LlmReply.model_validate_json` accepts `NaN` as a trade quantity. This leads to non-JSON-safe stored actions, which can break `GET /api/chat` until reset. The fix is `Field(allow_inf_nan=False)`.
- **WR-03** is confirmed. `attempt` catches only `AppError`, so an unexpected exception loses the record of trades that already executed.
- **WR-04** is confirmed. `make_client` uses `max_retries=1`, but the tests use `max_retries=0`.
- **WR-05**, **WR-06** and **IN-01 to IN-04** were not independently re-run. The code path for WR-05 is visible: `fetchHistory` has no cancellation.
- **IN-04**: the dev proxy timeout (180s) is below the worst-case backend time (up to 4 requests at 30s, plus SDK retries). It is only the dev proxy; production serves static files from the same origin.

## Anti-Patterns

No TBD, FIXME or XXX markers in the phase's source files. No stubs: the chat modules are substantive and wired.

## Known Deviations

- The 06-UI-REVIEW score is 17/24. The collapsed rail (`xl:w-10`, vertical "Chat" label) specified in UI-SPEC does not exist. ROADMAP SC2 only requires that the panel "collapses and expands", which holds functionally.
- SC4 strategy-ordering evidence and schema enforcement rest on 06-04's manual observation. The "extra required field" probe was not run (D4, human judgment); native success shows the gateway accepts `output_config`, not that it enforces the schema.

## Human Verification Required

1. **Docking and stacking.** At 1280px chat is a 320px right column; below 1024px it stacks under the dashboard.
2. **Collapse and expand.** Confirm that a collapsed chat gives space back, and decide whether the missing 40px rail is acceptable or needs a gap-closure plan.
3. **Slow reply.** In `npm run dev`, a reply taking more than 30s is delivered through the proxy.

## Gaps Summary

No ROADMAP success criterion fails in code. Status is `human_needed` because three layout and runtime items are checkable only by a person. Four review warnings (WR-01 to WR-04) are confirmed real. WR-01 and WR-02 are the most worth fixing before Phase 7, since E2E reset and chat flows will exercise them. I recommend triaging the 10 open dispositions.

---

_Verified: 2026-11-23_
_Verifier: Claude (gsd-verifier)_
