---
phase: "5"
slug: "trading-terminal-frontend"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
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
| TBD | TBD | TBD | UI-01 | T-5-static | `/api/*` never returns HTML; path traversal contained | pytest | `cd backend && uv run --extra dev pytest tests/api/test_frontend.py -q` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | UI-02 | — | N/A | vitest (fake EventSource) | `cd frontend && npx vitest run __tests__/status.test.ts` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | UI-03 | — | N/A | vitest | `cd frontend && npx vitest run __tests__/prices.test.ts` | partial | ⬜ pending |
| TBD | TBD | TBD | UI-04 / TEST-03 | — | N/A | vitest + RTL | `cd frontend && npx vitest run __tests__/flash.test.tsx` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | UI-06 / TEST-03 | — | N/A | vitest | `cd frontend && npx vitest run __tests__/portfolio.test.ts` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | UI-07 | — | N/A | vitest (pure mapper) | `cd frontend && npm test` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | UI-11 | — | N/A | vitest + RTL | `cd frontend && npx vitest run __tests__/header.test.tsx` | ❌ W0 | ⬜ pending |
| TBD | TBD | TBD | UI-05, 08, 09, 10, 12 | T-5-xss | Error `detail` rendered as text only | build + manual | `cd frontend && npm run build` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] Root `.gitignore`: anchor `lib/` to `/lib/` so `frontend/lib` is tracked, and commit the scaffold baseline by explicit paths
- [ ] `backend/tests/api/test_frontend.py`: static-serving tests with a `STATIC_DIR` tmp fixture
- [ ] `frontend/__tests__/flash.test.tsx`, `portfolio.test.ts`, `status.test.ts`
- [ ] `frontend/vitest.config.mts` rename

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Flash visibly peaks and fades in about 500 ms | UI-04 | jsdom cannot compute transitions | Serve `frontend/out` via uvicorn on :8000 and watch the price cells |
| Dot turns red when the backend stops and green after a restart | UI-02 | Needs a real process kill | Stop uvicorn, wait past the timeout, restart, and observe the dot |
| Click-to-chart, trade, reset, tablet width | UI-05, 09, 10, 12 | E2E is Phase 7 | Buy and sell AAPL, then Reset; resize to about 900 px |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 60s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
