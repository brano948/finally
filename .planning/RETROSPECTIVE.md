# Project Retrospective

*A living document updated after each milestone. Lessons feed forward into future planning.*

## Milestone: v1.0 — MVP

**Shipped:** 2026-12-08
**Phases:** 7 | **Plans:** 33 | **Tasks:** 60

### What Was Built
- Backend: FastAPI with SQLite seeded at startup, market-order trading with weighted average cost, 24h value history, 30-second snapshots, watchlist and one-call reset, and the SSE price stream
- Frontend: static Next.js terminal served by FastAPI with watchlist flash and sparklines, main chart, heatmap, P&L chart, positions table, trade bar and reset
- AI chat: `POST/GET /api/chat`, a three-strategy structured-output chain (native path won on the real gateway), mock mode and a clear missing-token error
- Container: multi-stage Containerfile (Node 22, Python 3.12, one worker), named volume, Windows and Mac/Linux start/stop scripts, and a Playwright E2E suite

### What Worked
- Small phases with their own verification, review and security reports caught real defects (snapshot atomicity, zero-price fills, NUL-byte path 500, non-finite chat quantities) before they shipped
- Mock mode first, then the real gateway, kept chat and E2E deterministic
- On a fresh machine the work reproduced as recorded: 447 backend tests, 96 frontend tests and 10 E2E tests (30 of 30 over three repeats) all passed

### What Was Inefficient
- Phases 5 to 7 stayed at `human_needed`, and phases 1 to 4 and 6 later showed as stale, because source files changed after their verifiers ran; the milestone closed as an override
- Docs drifted from the build: `compose.test.yml` was planned, replaced by `test/e2e-containers.mjs`, and still described in several docs until 2026-12-08
- A Windows clock-resolution tie makes `test_latest_snapshot_matches_valuation` flaky (about 1 run in 5); it was noted in two phases and never fixed
- `state.json` kept saying phases 5 to 7 were `in_progress` after the work was done

### Patterns Established
- Pure mapper and helper functions for frontend logic (`toHeatCells`, `toPositionRows`, `nextStatus`) so jsdom tests cover the logic without layout
- One shared service function for manual and LLM-driven trades and watchlist changes
- E2E through plain `podman run` with two containers (mock LLM and no token), driven by `test/e2e-containers.mjs`

### Key Lessons
1. Keep planning docs in step with the build as decisions change, or they mislead later readers
2. Layout behaviour needs a real browser check; jsdom only asserts class strings
3. Record or fix a known flaky test when it is first seen; two phases noted it and neither fixed it
4. Run `uv run --extra dev pytest`: pytest lives in the `dev` extra, so plain `uv run pytest` fails on a fresh checkout

### Cost Observations
- Model mix: not recorded
- Sessions: not recorded
- Notable: build, review and verification reports are archived in `.planning/milestones/v1.0-phases/`

---

## Cross-Milestone Trends

### Process Evolution

| Milestone | Sessions | Phases | Key Change |
|-----------|----------|--------|------------|
| v1.0 | not recorded | 7 | First full build on GSD with per-phase verification, review and security reports |

### Cumulative Quality

| Milestone | Tests | Coverage | Zero-Dep Additions |
|-----------|-------|----------|-------------------|
| v1.0 | 447 backend, 96 frontend, 10 E2E | not measured | not tracked |

### Top Lessons (Verified Across Milestones)

1. Not yet verified across milestones; v1.0 is the first
