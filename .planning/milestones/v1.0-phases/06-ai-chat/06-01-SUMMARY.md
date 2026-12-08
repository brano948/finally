---
phase: 06-ai-chat
plan: 01
subsystem: api
tags: [pydantic, pytest, llm-mock, structured-output]

requires:
  - phase: 03-portfolio-api
    provides: "normalize_ticker and normalize_quantity rules the reply schema deliberately leaves to execute_trade"
provides:
  - "LlmReply, TradeIn, WatchChangeIn pydantic models (reply contract for mock, SDK strategies, chat service)"
  - "mock_reply(text) deterministic CHAT-07 rule table"
  - "llm_mock() env switch read at call time"
  - "autouse clear_llm_env fixture keeping a developer .env out of every backend test"
affects: [06-02, 06-03, 06-04, 06-05, chat-service, chat-route]

actuals:
  tokens: 2743
  tasks: 3
  commits: 4

plan_head_before: e5c30ad031692110fe81c19f9377f52bb5b7485a
plan_head_after: 7262c1e78a80195e2439a32d11ad65862300b50c

tech-stack:
  added: []
  patterns:
    - "Value rules stay out of the reply schema (no gt/ge/length); per-action rules live in the shared trade service"
    - "Env switches read at call time (llm_mock) like db_path"
    - "Case-insensitive ASCII-only regex for mock ticker token"

key-files:
  created:
    - backend/app/llm/__init__.py
    - backend/app/llm/schema.py
    - backend/app/llm/mock.py
    - backend/tests/llm/test_mock_reply.py
    - backend/tests/llm/test_reply_schema.py
  modified:
    - backend/app/config.py
    - backend/tests/conftest.py

key-decisions:
  - "Reply schema carries no value constraints so one bad quantity never rejects a whole reply"
  - "Null trades/watchlist_changes parse as empty lists (assumption A6)"
  - "buyer and buyback trigger the mock buy; pinned by a test as the literal spec reading (assumption A7)"
  - "Mock add token regex is bounded to 5 chars and compiled with the ASCII flag so the Kelvin sign and long s cannot match"

requirements-completed: [CHAT-07, LLM-05, TEST-04]

coverage:
  - id: D1
    description: "Mock reply rule table: buy wins, whole-word add TICKER, fixed reply otherwise"
    requirement: CHAT-07
    verification:
      - kind: unit
        ref: "backend/tests/llm/test_mock_reply.py (24 tests)"
        status: pass
    human_judgment: false
  - id: D2
    description: "llm_mock switch and autouse env-clearing fixture"
    requirement: CHAT-07
    verification:
      - kind: unit
        ref: "backend/tests/llm/test_mock_reply.py#test_llm_mock_reads_env_at_call_time"
        status: pass
      - kind: unit
        ref: "backend/tests/llm/test_mock_reply.py#test_env_is_cleared_for_every_test"
        status: pass
    human_judgment: false
  - id: D3
    description: "Lenient reply parsing and malformed-shape rejection"
    requirement: LLM-05
    verification:
      - kind: unit
        ref: "backend/tests/llm/test_reply_schema.py (16 cases)"
        status: pass
    human_judgment: false

duration: 4min
completed: 2026-11-21
status: complete
---

# Phase 6 Plan 01: SDK-free chat core Summary

**Pydantic LlmReply schema (no value constraints, lenient enums and null lists), deterministic CHAT-07 mock reply with an ASCII-only bounded ticker regex, an llm_mock env switch, and an autouse fixture that strips ANTHROPIC_* and LLM_MOCK from every backend test.**

## Performance

- **Duration:** 4 min
- **Started:** 2026-11-21T22:36:25Z
- **Completed:** 2026-11-21T22:40:00Z
- **Tasks:** 3
- **Files modified:** 7 (5 created, 2 modified)

## Accomplishments
- Tracer: a message containing buy produces a validated LlmReply with one buy of 1 AAPL, wired schema to mock to test.
- Full mock rule table pinned by 24 tests including buy priority, trailing punctuation, non-matches, Kelvin sign, empty input and the buyer substring decision.
- Reply schema accepts bare messages, extra keys, mixed-case enums, null lists and loose quantities, and rejects the eight listed malformed shapes.

## Task Commits

1. **Task 1: tracer, buy becomes validated buy of 1 AAPL** - `e86e172` (feat)
2. **Task 2: complete mock rules, llm_mock, env fixture** - `31d6932` (feat)
3. **Task 3 RED: failing reply-schema tests** - `a3297a5` (test)
4. **Task 3 GREEN: lenient reply parsing** - `7262c1e` (feat)

**Plan metadata:** committed separately (docs: complete plan)

## TDD Gate Compliance (Task 3)

- **RED:** `tests/llm/test_reply_schema.py` run against the unchanged schema: 3 failed, 13 passed. Failures were `test_extra_keys_ignored_and_enums_lowercased` (literal_error on `Buy`/`ADD`), `test_null_lists_become_empty` (null rejected for lists) and `test_validating_twice_is_idempotent` (literal_error on `Buy`). Each failed on the planned assertion for the planned reason; the 13 passing cases are the malformed-shape rejections and loose-value parses that the plain schema already satisfies. Semantic assessment: valid RED. The `gsd check tdd-red-evidence` classifier was not run: pytest console output is not one of its supported report formats and the project does not run in `workflow.tdd_mode` for this plan; this is recorded as a gap rather than self-attested as classifier-verified.
- **GREEN:** field validators lower-casing `side` and `action` and mapping null lists to empty; all 40 llm tests pass.
- **REFACTOR:** none needed. The first GREEN draft used `field_validator(...)(fn)` attribute assignment; it was rewritten to standard decorated classmethods before the GREEN commit.

## Files Created/Modified
- `backend/app/llm/schema.py` - TradeIn, WatchChangeIn, LlmReply with lenient before-validators
- `backend/app/llm/mock.py` - mock_reply and FIXED_REPLY
- `backend/app/llm/__init__.py` - package marker
- `backend/app/config.py` - llm_mock()
- `backend/tests/conftest.py` - clear_llm_env autouse fixture
- `backend/tests/llm/test_mock_reply.py` - 24 mock and env tests
- `backend/tests/llm/test_reply_schema.py` - 16 parse and rejection cases

## Decisions Made
- No value constraints anywhere in the schema, so the SDK schema transform cannot push constraints into the local validation and reject a whole reply (per research Pattern 4).
- A6 and A7 followed as recorded in the plan.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Acceptance count for re.ASCII was 2, expected 1**
- **Found during:** Task 2 acceptance check
- **Issue:** My explanatory comment in mock.py also contained the literal text `re.ASCII`, so `grep -c` returned 2 against the `EXPECT==1` criterion.
- **Fix:** Reworded the comment to "ASCII flag"; count is 1.
- **Files modified:** backend/app/llm/mock.py
- **Committed in:** 31d6932

**2. [Process slip] Task 2 guard-mutation cleanup discarded uncommitted work**
- **Found during:** Task 2 guard-mutation check
- **Issue:** After removing `re.ASCII` to prove the Kelvin test fails, I used `git checkout -- app/llm/mock.py` to undo it. That restored the Task 1 commit and discarded the uncommitted Task 2 edits in that one file.
- **Fix:** Rewrote mock.py from the same content, re-ran tests (24 passed) and ruff before committing. No other file was touched and no tracked history was affected.
- **Committed in:** 31d6932

---

**Total deviations:** 1 auto-fixed (1 bug-level acceptance mismatch), plus 1 recovered process slip.
**Impact on plan:** None on scope or behavior.

## Issues Encountered
- `ruff format --check` reports 9 pre-existing files (including `tests/llm/test_mock_reply.py`) that would be reformatted. The plan gates on `ruff check`, which passes; formatting is out of scope and was not changed.

## Verification
- `uv run --extra dev pytest tests/llm -q`: 40 passed
- Full backend suite with the known flaky valuation test deselected: 383 passed, 1 deselected
- `uv run --extra dev ruff check app/ tests/`: all checks passed
- Prohibitions (not machine-verified, recalled): no `anthropic` import in app/llm (grep count 0); no gt/ge/length constraints in schema (grep count 0); nothing edited under backend/app/market, services or routes.

## User Setup Required

None - no external service configuration required.

## Known Stubs

None.

## Threat Flags

None - no new network, auth or file surface; T-6-01 and T-6-03 mitigations are in place (structural validation, env-clearing fixture).

## Next Phase Readiness
- LlmReply contract, mock_reply and llm_mock are ready for the SDK client (06-03) and chat service (06-04).

## Self-Check: PASSED

All created files exist on disk and commits e86e172, 31d6932, a3297a5, 7262c1e are on the branch.

---
*Phase: 06-ai-chat*
*Completed: 2026-11-21*
