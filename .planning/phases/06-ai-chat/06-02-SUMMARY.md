---
phase: 06-ai-chat
plan: 02
subsystem: api
tags: [fastapi, chat, sqlite, asyncio-lock, llm-mock]

requires:
  - phase: 06-ai-chat
    provides: "LlmReply schema, mock_reply, llm_mock switch, env-clearing fixture (plan 06-01)"
  - phase: 03-portfolio-api
    provides: "execute_trade, get_portfolio"
  - phase: 04-watchlist
    provides: "add_ticker, remove_ticker, list_watchlist"
provides:
  - "POST /api/chat and GET /api/chat on the mock path"
  - "services/chat.py: handle, run_actions, store, list_history, recent_history, build_context"
  - "llm/client.py check_configured and the fail-closed 503 branch plan 06-03 replaces"
  - "app.state.chat_lock serialising chat turns"
affects: [06-03, 06-04, 06-05, frontend-chat-panel]

actuals:
  tokens: 6200
  tasks: 3
  commits: 3

plan_head_before: 1cfc7a14d183c437329b219629a9f77fbbffba8b
plan_head_after: 9bc9dabdd3c8f02d6a730ad71979b18aacac35d6

tech-stack:
  added: []
  patterns:
    - "Per-action capture: attempt() awaits one action and converts AppError only into a failed status with its detail"
    - "Chat lock held by handle (async with lock) for the whole turn, passed in from app.state"
    - "503 raised before any row or trade is touched, so a failed chat stores nothing"

key-files:
  created:
    - backend/app/services/chat.py
    - backend/app/routes/chat.py
    - backend/app/llm/client.py
    - backend/tests/services/test_chat_service.py
    - backend/tests/api/test_chat_api.py
  modified:
    - backend/app/main.py

key-decisions:
  - "get_reply isolates the reply source (mock, config check, fail-closed) so plan 06-03 replaces one function body"
  - "A 503 stores nothing and executes nothing (assumption A4)"
  - "build_context and recent_history exist and are tested but handle does not call them in mock mode; 06-03 wires them to the real call"

requirements-completed: [CHAT-01, CHAT-02, CHAT-03, CHAT-04, CHAT-05, CHAT-06, LLM-04]

coverage:
  - id: D1
    description: "POST /api/chat mock buy executes 1 AAPL through execute_trade and returns message plus actions"
    requirement: CHAT-01
    verification:
      - kind: integration
        ref: "backend/tests/api/test_chat_api.py#test_post_mock_buy_executes_and_returns_actions"
        status: pass
    human_judgment: false
  - id: D2
    description: "Per-action capture: failed trades and watchlist changes are recorded and later actions still run"
    requirement: CHAT-04
    verification:
      - kind: unit
        ref: "backend/tests/services/test_chat_service.py (failed trade, identical trades, duplicate add, remove missing)"
        status: pass
    human_judgment: false
  - id: D3
    description: "History storage order, GET /api/chat, 20-message window and portfolio context"
    requirement: CHAT-02
    verification:
      - kind: unit
        ref: "backend/tests/services/test_chat_service.py (store order, list_history, recent_history, build_context)"
        status: pass
      - kind: integration
        ref: "backend/tests/api/test_chat_api.py#test_history_lists_user_then_assistant"
        status: pass
    human_judgment: false
  - id: D4
    description: "Message validation: trimmed, blank and over 2000 rejected, 2000 accepted"
    requirement: CHAT-01
    verification:
      - kind: integration
        ref: "backend/tests/api/test_chat_api.py (blank, 2001, 2000 cases)"
        status: pass
    human_judgment: false
  - id: D5
    description: "Chat lock serialises two chats"
    requirement: CHAT-06
    verification:
      - kind: unit
        ref: "backend/tests/services/test_chat_service.py#test_handle_waits_for_the_chat_lock"
        status: pass
    human_judgment: false
  - id: D6
    description: "Missing-token 503 naming every missing variable, no values echoed, nothing stored; health and trading unaffected"
    requirement: LLM-04
    verification:
      - kind: integration
        ref: "backend/tests/api/test_chat_api.py (missing token, names without values, fail closed, health and trade)"
        status: pass
    human_judgment: false

duration: 10min
completed: 2026-11-21
status: complete
---

# Phase 6 Plan 02: Chat endpoints on the mock path Summary

**POST and GET /api/chat on the deterministic mock path: shared-service action runner with per-action capture, one-block history storage, a chat lock, the 20-message context builder, and a 503 that names missing ANTHROPIC variables without echoing values.**

## Performance

- **Duration:** about 10 min
- **Completed:** 2026-11-21T22:46:13Z
- **Tasks:** 3
- **Files modified:** 6 (5 created, 1 modified)

## Accomplishments
- Tracer: a buy message through the route, lock, mock reply, execute_trade and one-block store returns the executed AAPL buy, and the position shows in the portfolio.
- Each trade and watchlist change runs alone; AppError becomes a failed status with its detail and later actions still run.
- GET /api/chat returns history oldest first with a rowid tiebreak; the context window is exactly 20.
- With no token, POST /api/chat gives 503 chat_unavailable, stores nothing and executes nothing; health and trade endpoints keep working.

## Task Commits

1. **Task 1: tracer, POST /api/chat buy executes one AAPL buy** - `de6c2a2` (feat)
2. **Task 2: per-action capture, history, context window** - `715a052` (feat)
3. **Task 3: missing-token 503 and fail-closed branch** - `9bc9dab` (feat)

**Plan metadata:** committed separately (docs: complete plan)

## Files Created/Modified
- `backend/app/services/chat.py` - handle, get_reply, run_actions, attempt, store, list_history, recent_history, build_context
- `backend/app/routes/chat.py` - POST and GET /api/chat, ChatRequest with trim and 1-2000 bounds
- `backend/app/llm/client.py` - check_configured
- `backend/app/main.py` - chat router and app.state.chat_lock
- `backend/tests/services/test_chat_service.py` - 9 service tests
- `backend/tests/api/test_chat_api.py` - 10 API tests

## Decisions Made
- get_reply is the single seam for the reply source; 06-03 replaces only its fail-closed line.
- build_context and recent_history are built and tested here but not called by handle in mock mode (no model is called); 06-03 sends them on the real path.

## Deviations from Plan

None - plan executed exactly as written. Task 1's lock-as-argument wording was applied directly in the first version of handle rather than as a later edit; the end state is identical.

## Issues Encountered

None. The test at tests/services/test_valuation.py::test_latest_snapshot_matches_valuation is the known flaky test and was deselected as the plan specifies.

## Verification
- `uv run --extra dev pytest -q --deselect tests/services/test_valuation.py::test_latest_snapshot_matches_valuation`: 402 passed, 1 deselected
- `uv run --extra dev ruff check app/ tests/`: all checks passed
- Prohibitions recalled, not machine-verified: no anthropic import under app (grep 0); no `except Exception` in chat.py (grep 0); market, portfolio, watchlist and reset services not modified.

## User Setup Required

None - no external service configuration required.

## Known Stubs

None. The "AI gateway client is not connected yet" 503 is an intentional fail-closed branch that plan 06-03 replaces with the SDK call.

## Threat Flags

None - T-6-05 (fixed detail strings, names only), T-6-06 (chat lock plus lock test) and T-6-07 (parameterised SQL) mitigations are in place.

## Next Phase Readiness
- 06-03 can replace the body of get_reply after check_configured with the SDK call and pass build_context and recent_history into it.

## Self-Check: PASSED

Created files exist on disk; commits de6c2a2, 715a052, 9bc9dab are on the branch.

---
*Phase: 06-ai-chat*
*Completed: 2026-11-21*
