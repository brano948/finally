---
phase: 05-trading-terminal-frontend
plan: 09
subsystem: api
tags: [fastapi, starlette, static-fallback, pathlib, gap-closure]

requires:
  - phase: 05-trading-terminal-frontend
    provides: static index fallback and traversal guard (plan 05-02)
provides:
  - page_for returns the index for any path containing a NUL character, so GET /%00 returns 200 instead of 500
  - three NUL-path regression cases pinning the fix and the /api JSON 404 contract
affects: [05-trading-terminal-frontend verification gap 1, review finding WR-01]

actuals:
  tokens: 300
  tasks: 3
  commits: 2
plan_head_before: 20790adcbf0523421ef5b542216ec385690a135e
plan_head_after: af49e426b8aa25b82139d86db08ad4f0eca70228

tech-stack:
  added: []
  patterns: ["Guard prevents the error before Path.resolve() instead of catching it"]

key-files:
  created: []
  modified:
    - backend/app/frontend.py
    - backend/tests/api/test_frontend.py

key-decisions:
  - "Guard tests for the NUL character only; probe evidence showed no other input breaks the fallback"
  - "Early return of index, no try/except, traversal and is_file checks untouched"

requirements-completed: [UI-01]

coverage:
  - id: D1
    description: "GET /%00 and /foo%00.js return the index page with 200 instead of a 500"
    requirement: UI-01
    verification:
      - kind: unit
        ref: "backend/tests/api/test_frontend.py#test_nul_byte_path_serves_index"
        status: pass
    human_judgment: false
  - id: D2
    description: "GET /api/%00 keeps the JSON 404 body with error not_found"
    requirement: UI-01
    verification:
      - kind: unit
        ref: "backend/tests/api/test_frontend.py#test_nul_byte_api_path_keeps_json_404"
        status: pass
    human_judgment: false
  - id: D3
    description: "Live curl of /%00 against a running app prints 200 (deferred human check from the plan)"
    requirement: UI-01
    verification: []
    human_judgment: true
    rationale: "Plan defers the live curl --path-as-is check to end-of-phase; unit tests already cover it through TestClient"

duration: 8min
completed: 2026-11-22
status: complete
---

# Phase 5 Plan 09: NUL-path fallback guard Summary

**page_for in the static fallback returns the index for any path containing a NUL character, closing the GET /%00 500 error (gap 1, WR-01), proven red then green.**

## Performance

- **Duration:** 8 min
- **Started:** 2026-11-22T21:29:26Z
- **Completed:** 2026-11-22T21:37:00Z
- **Tasks:** 3
- **Files modified:** 2

## Accomplishments
- Root cause (reproduced first): `Path.resolve()` in `page_for` raises `ValueError: stat: embedded null character in path` inside the 404 handler, which surfaces as a 500.
- Added a one-line early return of `index` when the path contains `"\x00"`; the traversal guard, `is_file()` check and the `/api` JSON 404 path are unchanged.
- Backend gate green: 439 passed, 1 deselected; ruff clean; dependency files, errors, main, market and conftest have no diff against b335299.

## Red Evidence (Task 1, against the unmodified page_for)

Command: `uv run --extra dev pytest tests/api/test_frontend.py -q -k nul_byte`

```
  File "...\backend\app\frontend.py", line 28, in page_for
    candidate = (root / path.lstrip("/")).resolve()
  ...
ValueError: stat: embedded null character in path
FAILED tests/api/test_frontend.py::test_nul_byte_path_serves_index[/%00] - Va...
FAILED tests/api/test_frontend.py::test_nul_byte_path_serves_index[/foo%00.js]
2 failed, 1 passed, 11 deselected in 1.78s
```

Green (Task 2): `tests/api/test_frontend.py` reports `14 passed`.

## Task Commits

1. **Task 1: NUL-path regression tests (red)** - `98d951b` (test)
2. **Task 2: Guard page_for against a NUL character (green)** - `af49e42` (fix)
3. **Task 3: Backend gate and scope checks** - verification only, no commit

**Plan metadata:** committed with this SUMMARY (docs).

## Files Created/Modified
- `backend/app/frontend.py` - early return of the index in `page_for` for a path with a NUL character; docstring updated
- `backend/tests/api/test_frontend.py` - `import pytest`, parametrized `test_nul_byte_path_serves_index` (/%00, /foo%00.js), `test_nul_byte_api_path_keeps_json_404`

## Decisions Made
- Guard covers NUL only, per the plan's probe evidence; written as the `\x00` escape (0 raw NUL bytes in the file, verified).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None. The tracer feedback gate: Task 1 `<verify>` re-ran end-to-end and passed (red signal present, frontend.py unchanged vs b335299), then expansion proceeded.

## Known Stubs

None.

## Threat Flags

None. T-05-16 mitigated; T-05-03, T-05-04 and T-05-SC unchanged and re-verified by the existing tests and the Task 3 diff gate.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Gap 1 closed. Deferred human check for end-of-phase: `curl --path-as-is -s -o /dev/null -w "%{http_code}" "http://localhost:8000/%00"` should print 200 and the same under `/api/` should print 404.
- Plan 05-10 remains.

## Self-Check: PASSED

- backend/app/frontend.py and backend/tests/api/test_frontend.py exist; commits 98d951b and af49e42 are ancestors of HEAD.
- Task 1 criteria: 2 `test_nul_byte` defs, 1 `import pytest`, 13 test defs, ruff 0, red check exit 0, frontend.py diff clean at that point.
- Task 2 criteria: `"\x00" in path` count 1, raw NUL bytes 0, `is_relative_to(root)` 1, `is_api_path(path)` 1, 14 passed, ruff 0.
- Task 3 criteria: 439 passed 1 deselected, ruff 0, scope diff 0.
- `git ls-files .env NUL` returns nothing.

---
*Phase: 05-trading-terminal-frontend*
*Completed: 2026-11-22*
