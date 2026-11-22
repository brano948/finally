---
phase: "5"
slug: "trading-terminal-frontend"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-11-20"
---

# Phase 5: Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | Frontend: vitest 5.1.1, jsdom 31, @testing-library/react 16.3.3, jest-dom. Backend: pytest (`uv run --extra dev pytest`) |
| **Config file** | `frontend/vitest.config.ts` (to be renamed `.mts`), `backend/pyproject.toml` |
| **Quick run command** | `cd frontend && npm test` (backend tasks: `cd backend && uv run --extra dev pytest -q`) |
| **Full suite command** | `cd frontend && npm test && npm run lint && npm run build && cd ../backend && uv run --extra dev pytest -q && uv run --extra dev ruff check app/ tests/` |
| **Estimated runtime** | ~60 seconds |

jsdom has no `EventSource`, `ResizeObserver` or `Element.animate`. Stub EventSource, test charts through pure data functions, and do not assert computed transition colours.

---

## Sampling Rate

- **After every task commit:** Run the quick run command
- **After every plan wave:** Run the full suite command
- **Before `/gsd-verify-work`:** The full suite must be green, plus one manual browser pass at `http://localhost:8000`
- **Max feedback latency:** 60 seconds

---

## Per-Task Verification Map

Task IDs are filled in by the planner. Each row below is keyed by requirement.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| see plans | 05-02, 05-09 | 1 | UI-01 | T-5-static | `/api/*` never returns HTML; path traversal contained | pytest | `cd backend && uv run --extra dev pytest tests/api/test_frontend.py -q` | ✅ | ✅ green |
| see plans | 05-03, 05-05 | 2-4 | UI-02 | — | N/A | vitest (fake EventSource) | `cd frontend && npx vitest run __tests__/status.test.ts` | ✅ | ✅ green |
| see plans | 05-03, 05-04 | 2-3 | UI-03 | — | N/A | vitest | `cd frontend && npx vitest run __tests__/prices.test.ts` | ✅ | ✅ green |
| see plans | 05-03, 05-04 | 2-3 | UI-04 / TEST-03 | — | N/A | vitest + RTL | `cd frontend && npx vitest run __tests__/flash.test.tsx` | ✅ | ✅ green |
| see plans | 05-06 | 5 | UI-06 / TEST-03 | — | N/A | vitest | `cd frontend && npx vitest run __tests__/portfolio.test.ts` | ✅ | ✅ green |
| see plans | 05-06 | 5 | UI-07 | — | N/A | vitest (pure mapper) | `cd frontend && npm test` | ✅ | ✅ green |
| see plans | 05-05 | 4 | UI-11 | — | N/A | vitest + RTL | `cd frontend && npx vitest run __tests__/header.test.tsx` | ✅ | ✅ green |
| see plans | 05-05, 05-07, 05-08, 05-10 | 4-7 | UI-05, 08, 09, 10, 12 | T-5-xss | Error `detail` rendered as text only | build + manual | `cd frontend && npm run build` | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] Root `.gitignore`: anchor `lib/` to `/lib/` so `frontend/lib` is tracked, and commit the scaffold baseline by explicit paths
- [x] `backend/tests/api/test_frontend.py`: static-serving tests with a `STATIC_DIR` tmp fixture
- [x] `frontend/__tests__/flash.test.tsx`, `portfolio.test.ts`, `status.test.ts`
- [x] `frontend/vitest.config.mts` rename

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Flash visibly peaks and fades in about 500 ms | UI-04 | jsdom cannot compute transitions | Serve `frontend/out` via uvicorn on :8000 and watch the price cells |
| Dot turns red when the backend stops and green after a restart | UI-02 | Needs a real process kill | Stop uvicorn, wait past the timeout, restart, and observe the dot |
| Click-to-chart, trade, reset, tablet width | UI-05, 09, 10, 12 | E2E is Phase 7 | Buy and sell AAPL, then Reset; resize to about 900 px |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 60s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** validated 2026-11-22 (backend 439 passed, frontend 81 passed, tsc and build clean)

## Validation Audit

| Metric | Count |
|--------|-------|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |
