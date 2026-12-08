---
phase: 06-ai-chat
plan: 03
subsystem: api
tags: [anthropic, structured-output, httpx2, llm, error-classification]

requires:
  - phase: 06-ai-chat
    provides: "LlmReply schema, check_configured, get_reply seam, build_context, recent_history (plans 06-01, 06-02)"
provides:
  - "anthropic 2.12.0 dependency"
  - "llm/client.py: make_client, native, forced_tool, json_text, ADVANCE, STRATEGIES, ask"
  - "Real chat path behind LLM_MOCK: portfolio context plus last 20 messages sent to the model"
  - "tests/llm/test_llm_client.py: MockTransport tests for every branch of the chain"
affects: [06-04, 06-05]

actuals:
  tokens: 5873
  tasks: 3
  commits: 2

plan_head_before: 3f417e3475e3dd2768ec148d473ebd409969ca87
plan_head_after: b2927db5a0eac7b8aebbd23604f32cc51dad0be3

tech-stack:
  added: [anthropic 2.12.0, httpx2 2.16.2 (transitive), jiter, docstring-parser, opentelemetry-api, truststore, sniffio, httpcore2]
  patterns:
    - "One AsyncAnthropic per request, opened with async with, credentials passed explicitly"
    - "Strategy chain with explicit exception classification and no bare except"
    - "SDK tests drive the real SDK over httpx2.MockTransport via a monkeypatched make_client"

key-files:
  created:
    - backend/tests/llm/test_llm_client.py
  modified:
    - backend/app/llm/client.py
    - backend/app/services/chat.py
    - backend/tests/api/test_chat_api.py
    - backend/pyproject.toml
    - backend/uv.lock

key-decisions:
  - "auth_token and base_url are passed explicitly so ANTHROPIC_API_KEY in the environment cannot override the token"
  - "401 and 403 stop at once; 429, 5xx, timeout and connection errors stop at once; 400, 404, 422 and malformed replies advance"
  - "Failure details are fixed strings; only the exception class name and status code are logged"
  - "get_reply became async and takes db and cache so it can build the context"

requirements-completed: [LLM-01, LLM-02, LLM-03, LLM-05]

coverage:
  - id: D1
    description: "Client built from env with explicit Bearer auth, model read at call time, output_config sent"
    requirement: LLM-01
    verification:
      - kind: unit
        ref: "backend/tests/llm/test_llm_client.py (bearer header, model from env, json_schema output format, make_client token)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Strategy order native, forced_tool, json_text with the winner logged"
    requirement: LLM-02
    verification:
      - kind: unit
        ref: "backend/tests/llm/test_llm_client.py#test_the_winning_strategy_is_logged_once"
        status: pass
    human_judgment: false
  - id: D3
    description: "401, 403, 429, 5xx and connection errors give 503 chat_unavailable after one request"
    requirement: LLM-03
    verification:
      - kind: unit
        ref: "backend/tests/llm/test_llm_client.py (auth, overload and server errors, connection failure)"
        status: pass
    human_judgment: false
  - id: D4
    description: "Fully malformed reply gives 503 after exactly four requests with no malformed text in the detail; a failed chat stores and executes nothing"
    requirement: LLM-05
    verification:
      - kind: unit
        ref: "backend/tests/llm/test_llm_client.py#test_all_strategies_malformed_gives_503_after_four_requests"
        status: pass
      - kind: integration
        ref: "backend/tests/api/test_chat_api.py#test_configured_gateway_failure_stores_nothing"
        status: pass
    human_judgment: false
  - id: D5
    description: "Behaviour against the real gateway (Bearer accepted, output_config supported, 400 and 404 codes on rejection)"
    requirement: LLM-02
    human_judgment: true
    rationale: "Assumptions A1 and A8 are unproven offline; plan 06-04 runs against a valid token"

duration: 20min
completed: 2026-11-22
status: complete
---

# Phase 6 Plan 03: Real LLM path Summary

**anthropic 2.12.0 behind LLM_MOCK: a native, forced-tool, JSON-text strategy chain over one explicitly configured AsyncAnthropic, with every failure class mapped to a fixed 503 and every branch proven offline over httpx2.MockTransport.**

## Performance

- **Duration:** about 20 min
- **Completed:** 2026-11-22
- **Tasks:** 3 (1 checkpoint approved by the user, 2 committed)
- **Files modified:** 6 (1 created, 5 modified)

## Accomplishments
- Package gate: the user approved the legitimacy checkpoint; `uv add anthropic` resolved 2.12.0 and the lock diff added only anthropic and its dependencies (docstring-parser, httpcore2, httpx2, httpx2-jsfetch, jiter, opentelemetry-api, sniffio, truststore).
- Tracer: native strategy through the real SDK, wired into `get_reply`, which now sends the build_context JSON and the last 20 messages plus the new message.
- Fallbacks: forced tool call and JSON text with one correction retry; a malformed reply on every strategy gives 503 after exactly four requests.
- Classification: 401 and 403 stop after one request; 429, 5xx, timeout and connection errors stop after one request; 400, 404, 422 and malformed replies advance.

## Task Commits

1. **Task 1: package legitimacy checkpoint** - approved by the user, no commit
2. **Task 2: tracer, native strategy and service hook** - `34af312` (feat)
3. **Task 3: fallbacks and error classification** - `b2927db` (feat)

**Plan metadata:** committed separately (docs: complete plan)

## Files Created/Modified
- `backend/app/llm/client.py` - make_client, native, forced_tool, json_text, ask
- `backend/app/services/chat.py` - async get_reply calling ask with SYSTEM_PROMPT, context and history
- `backend/tests/llm/test_llm_client.py` - 17 test functions (63 collected with parametrize across tests/llm)
- `backend/tests/api/test_chat_api.py` - obsolete fail-closed test replaced
- `backend/pyproject.toml`, `backend/uv.lock` - anthropic>=2.12.0

## Decisions Made
- Credentials are passed explicitly to AsyncAnthropic; the model is read from ANTHROPIC_MODEL inside `ask` on every call.
- Details are fixed strings; logs carry only the exception class name and status code (T-6-08).
- No bare `except Exception` anywhere in client.py (grep count 0).

## Deviations from Plan

**1. [Rule 1 - Bug] Obsolete API test replaced**
- **Found during:** Task 2
- **Issue:** `test_configured_gateway_without_client_fails_closed` asserted the "client is not connected yet" 503 that this plan removes; it would otherwise make a real connection to gateway.invalid.
- **Fix:** Replaced with `test_configured_gateway_failure_stores_nothing`, which stubs `ask` to raise chat_unavailable and asserts the 503, no chat rows and no position.
- **Files modified:** backend/tests/api/test_chat_api.py
- **Commit:** 34af312

**2. [Rule 3 - Blocking] get_reply made async with db and cache parameters**
- **Found during:** Task 2
- **Issue:** the plan says to call ask from the service, but building the context needs db and cache, and ask is a coroutine.
- **Fix:** `get_reply(db, cache, message)` is async and handle awaits it; the mock branch is unchanged.
- **Files modified:** backend/app/services/chat.py
- **Commit:** 34af312

**3. Test seam.** The plan's `gateway()` helper builds the client and returns the request list; here it is a fixture that also monkeypatches `make_client`, because `ask(system, messages)` opens its own client. Behaviour tested is the same.

**Total deviations:** 3 (1 bug, 1 blocking, 1 test-structure note). **Impact:** none on the contract.

## Issues Encountered

Heredoc escaping turned `\n` into a literal newline in two generated edits (chat.py and client.py); caught by ruff parse errors and by the diff, and fixed with the Edit tool before any commit. The flaky `test_latest_snapshot_matches_valuation` was deselected as instructed.

## Verification
- `uv run --extra dev pytest -q --deselect tests/services/test_valuation.py::test_latest_snapshot_matches_valuation`: 425 passed, 1 deselected
- `uv run --extra dev pytest tests/llm -q`: 63 passed
- `uv run --extra dev ruff check app/ tests/`: all checks passed
- Acceptance greps: native 1, forced_tool 1, json_text 1, auth_token= 1, next( 2, except Exception 0, tests 17 (>= 10)
- Guard mutation: letting ValueError ride the auth branch (a proxy for "401 advances") made 3 tests fail; the file was restored and all pass again.
- market, portfolio, watchlist and reset services unchanged (git diff empty).

## Authentication Gates

None during execution. The package legitimacy checkpoint was approved by the user ("approve").

## User Setup Required

None for this plan. A valid ANTHROPIC_AUTH_TOKEN is needed for the live gateway proof in plan 06-04.

## Known Stubs

None.

## Threat Flags

None. T-6-08 to T-6-11 and T-6-SC are mitigated as planned. Assumptions A1 (gateway returns 400, 404 or 422 on unsupported output_config or tools) and A8 (Bearer accepted) remain unverified until 06-04.

## Next Phase Readiness
- 06-04 can run the real gateway proof; if the gateway rejects with a different status class, adjust ADVANCE.

## Self-Check: PASSED

client.py and test_llm_client.py exist on disk; commits 34af312 and b2927db are on the branch; all acceptance criteria re-run and pass.

---
*Phase: 06-ai-chat*
*Completed: 2026-11-22*
