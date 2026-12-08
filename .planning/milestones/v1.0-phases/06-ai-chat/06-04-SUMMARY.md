---
phase: 06-ai-chat
plan: 04
subsystem: api
tags: [anthropic, gateway, structured-output, live-verification]

requires:
  - phase: 06-ai-chat
    provides: "Real LLM path with the native, forced_tool, json_text chain (plan 06-03)"
provides:
  - "Live proof of success criterion 4: portfolio answer, chat trade, bad-token rejection"
  - "Recorded winning strategy, latency and Bearer acceptance in STATE.md"
affects: [06-05, 06-06]

actuals:
  tokens: 2500
  tasks: 2
  commits: 0

plan_head_before: c5a7374f2efd29bd1544a131dec21ac7398ad13d
plan_head_after: c5a7374f2efd29bd1544a131dec21ac7398ad13d

tech-stack:
  added: []
  patterns:
    - "Live observation run on port 8001 with a temporary DB_PATH and a per-process environment override for the bad token"

key-files:
  created: []
  modified:
    - .planning/STATE.md

key-decisions:
  - "No code change: no observation contradicted an assumption, so the strategy chain and ADVANCE classes stay as built"

requirements-completed: [LLM-01, LLM-02, LLM-03]

coverage:
  - id: D1
    description: "Portfolio question answered from the context on the real gateway via the native strategy"
    requirement: LLM-02
    verification:
      - kind: manual
        ref: "live POST /api/chat, 200 in 3.02 s, reply cites $10,000.00 and 0 positions, log line 'LLM reply via strategy native'"
        status: pass
    human_judgment: false
  - id: D2
    description: "buy 2 MSFT through chat executes via execute_trade and shows in GET /api/portfolio"
    requirement: LLM-02
    verification:
      - kind: manual
        ref: "live POST /api/chat, 200 in 2.19 s, executed buy of 2 MSFT, portfolio shows MSFT quantity 2.0 and cash 9160.38"
        status: pass
    human_judgment: false
  - id: D3
    description: "Bad token gives 503 chat_unavailable after exactly one gateway request"
    requirement: LLM-03
    verification:
      - kind: manual
        ref: "live POST /api/chat with an environment-override bad token: 503, one request ending 401, nothing executed"
        status: pass
    human_judgment: false
  - id: D4
    description: "Schema enforcement by the gateway (not just schema-shaped replies by chance)"
    requirement: LLM-02
    human_judgment: true
    rationale: "The extra-required-field probe from Open Question 1 was not run; native succeeding shows acceptance of output_config, not enforcement (Pitfall 5)"

duration: 15min
completed: 2026-11-22
status: complete
---

# Phase 6 Plan 04: Live gateway verification Summary

**The real gateway accepts the SDK's Bearer token and output_config: native structured output won on every successful chat in 2 to 3 seconds, "buy 2 MSFT" executed through the shared trade service, and a bad token gave 503 after exactly one gateway request.**

## Performance

- **Duration:** about 15 min
- **Completed:** 2026-11-22
- **Tasks:** 2 (1 checkpoint satisfied by the user reply ".env is set again", 1 executed)
- **Files modified:** 1 (.planning/STATE.md)

## Accomplishments
- Observation 1: portfolio question returned 200 in 3.02 s citing cash of $10,000.00 and 0 positions; the log named `LLM reply via strategy native`.
- Observation 2: "buy 2 MSFT" returned 200 in 2.19 s with one executed trade; GET /api/portfolio showed an MSFT position of quantity 2.0 and cash 9160.38.
- Observation 3: an invalid token supplied only as a process environment override gave 503 `chat_unavailable` ("AI gateway rejected the token") in 0.6 s, with exactly one gateway request (401) and no state change.
- Observation 4: latency is far inside the 30 s per-call timeout and the 180000 ms dev proxy timeout (A2, A3 hold); Bearer is accepted (A8 confirmed); native accepted output_config so no fallback status was produced (A1 not exercised).
- The real token was absent from every captured log and response (0 occurrences), the bad-token literal was absent from the logs, and `.env` is untracked.

## Task Commits

1. **Task 1: supply a current token (checkpoint:human-action)** - satisfied by the user, no commit
2. **Task 2: four live observations recorded in STATE.md** - metadata only, committed with this summary (no production code changed)

**Plan metadata:** committed separately (docs: complete plan)

## Files Created/Modified
- `.planning/STATE.md` - Phase 6 observations section; the Phase 6 gateway blocker marked resolved

## Decisions Made
- No code was changed. The plan permits code changes only if an observation contradicts an assumption, and none did.

## Deviations from Plan

None - plan executed exactly as written. One optional extra, a confirmation chat after restoring the normal environment, was blocked by the permission classifier and not retried; the bad-token value was only ever a per-process override, so nothing needed restoring.

## Issues Encountered

- A first server start attempt was denied by the safety check because it contained `rm -f $T/*`; it was rewritten with literal paths.
- The final post-restore confirmation chat (server restart plus one request) was blocked by the permission classifier. It was not worked around.

## Verification
- Task 2 automated verify: `Phase 6 observations` count 1, `LLM reply via strategy` count 1, `invalid-token-check` count 0, `ANTHROPIC_AUTH_TOKEN=` count 0, `git ls-files .env` 0: all pass.
- Servers on port 8001 stopped (port free); temporary databases, logs and probe script deleted.

## Authentication Gates

Task 1 was the plan's own human-action gate; the user replied that .env was set again and the live token worked (200 from the gateway).

## User Setup Required

None remaining. A human-check item stays open: the developer should confirm the recorded strategy and latency are plausible for the configured model.

## Known Stubs

None.

## Threat Flags

None. T-6-12 and T-6-13 are mitigated: no token text was written anywhere, and `.env` is untracked.

## Next Phase Readiness
- Open item for the verifier: the gateway's enforcement of the schema (versus accepting the field) is unproven; a probe with a schema field the prompt never mentions would settle it.
- 06-05 and 06-06 are not blocked by anything found here.

## Self-Check: PASSED

STATE.md contains the Phase 6 observations section and all acceptance criteria re-run and pass; this plan produced no code commits (docs-only, count 0 is legitimate).

---
*Phase: 06-ai-chat*
*Completed: 2026-11-22*
