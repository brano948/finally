# Phase 5 Plan 02: Static Frontend Serving Summary

FastAPI serves the static frontend at `/`, returns index.html for unknown non-API GET and HEAD paths, and keeps the JSON error contract for every `/api` path.

---
phase: 05-trading-terminal-frontend
plan: 02
subsystem: backend
tags: [static-serving, fastapi, fallback, ui-01]
requires: []
provides: [static_dir, mount_frontend, index fallback for non-API paths]
affects: [backend/app/main.py, backend/app/config.py, backend/tests/api]
tech-stack:
  added: []
  patterns: [exception handler replacement for 404 fallback, containment check before FileResponse]
key-files:
  created: [backend/app/frontend.py, backend/tests/api/test_frontend.py]
  modified: [backend/app/config.py, backend/app/main.py, backend/tests/api/conftest.py]
key-decisions:
  - "mount_frontend re-registers the StarletteHTTPException handler after register_handlers, so only non-API GET and HEAD 404s change; every other case delegates to http_error_handler."
  - "The file branch serves a file only when its resolved path lies inside the resolved static root; otherwise it serves index.html."
  - "API test fixtures point STATIC_DIR at a missing directory so a built frontend/out cannot change API test results."
requirements-completed: [UI-01]
duration: 4 min
completed: 2026-11-22
commits: 3
plan_head_before: 34446c1a2e337d0a33f1996ae885ab8cfd707e3d
plan_head_after: 6ef70399bc60385ef81877c07839c32d4ada2efa
actuals:
  tokens: 2026
  tasks: 3
  commits: 3
coverage:
  - deliverable: "GET / serves static index.html (200, text/html)"
    verification:
      - kind: test
        ref: "backend/tests/api/test_frontend.py#test_root_serves_index_html"
        status: pass
    human_judgment: false
  - deliverable: "Unknown non-API GET/HEAD paths return index.html; existing files under the static root are served exactly"
    verification:
      - kind: test
        ref: "backend/tests/api/test_frontend.py#test_head_root_returns_empty_body"
        status: pass
      - kind: test
        ref: "backend/tests/api/test_frontend.py#test_unknown_path_serves_index"
        status: pass
      - kind: test
        ref: "backend/tests/api/test_frontend.py#test_existing_file_served_exactly"
        status: pass
    human_judgment: false
  - deliverable: "/api paths, wrong methods and POST to unknown paths keep the JSON error contract"
    verification:
      - kind: test
        ref: "backend/tests/api/test_frontend.py#test_unknown_api_path_keeps_json_404"
        status: pass
      - kind: test
        ref: "backend/tests/api/test_frontend.py#test_api_wrong_method_keeps_json_405"
        status: pass
      - kind: test
        ref: "backend/tests/api/test_frontend.py#test_post_unknown_path_is_json_404"
        status: pass
    human_judgment: false
  - deliverable: "Traversal requests never return files outside the static root"
    verification:
      - kind: test
        ref: "backend/tests/api/test_frontend.py#test_traversal_returns_index_not_secret"
        status: pass
    human_judgment: false
  - deliverable: "Live uvicorn on port 8001 serves index for root and deep path, JSON not_found for unknown API path"
    verification:
      - kind: command
        ref: "uvicorn app.main:app --port 8001 with STATIC_DIR set; curl / , /x/y, /api/nope"
        status: pass
    human_judgment: false
---

## Performance

- **Duration:** about 4 min (227 s, measured from the plan-start sentinel)
- **Started:** 2026-11-22T14:28:32Z
- **Completed:** 2026-11-22T14:32:19Z
- **Tasks:** 3
- **Files changed:** 5 (all in the plan's `files_modified`)

## Accomplishments

- `static_dir()` in `backend/app/config.py` reads `STATIC_DIR` at call time, defaulting to `frontend/out` under the repo root.
- `mount_frontend(app, root)` in `backend/app/frontend.py` returns without registering when `root/index.html` is missing. Otherwise it replaces the StarletteHTTPException handler: non-API GET and HEAD 404s get the index or a contained file, and everything else awaits `http_error_handler`.
- `create_app` in `backend/app/main.py` calls `mount_frontend(app, static_dir())` as its last statement, after `register_handlers`.
- `test_frontend.py` holds eleven tests covering root, HEAD, fallback, file serving, the API JSON 404/405 contract, POST, traversal, missing static dir, and sixteen concurrent fallback requests.
- `client` and `frozen_client` fixtures in `conftest.py` point `STATIC_DIR` at a missing path.
- The backend suite passes (436 passed, 1 deselected). Ruff is clean. `backend/app/market`, `backend/tests/market`, `errors.py`, `pyproject.toml` and `uv.lock` are unchanged.
- Live check on port 8001 passed; the listener was stopped by PID and port 8001 has no listener afterwards.

## Task Commits

1. **Task 1: root page through create_app** - `1063cd7` (feat)
2. **Task 2: fallback, file branch, API contract** - `20d45bb` (feat)
3. **Task 3: fixture isolation, concurrency test** - `6ef7039` (test)

## Files Created/Modified

- `backend/app/frontend.py` - new; `mount_frontend`, `is_api_path`, containment-checked file branch
- `backend/app/config.py` - added `static_dir()`
- `backend/app/main.py` - imports and calls `mount_frontend(app, static_dir())`
- `backend/tests/api/test_frontend.py` - new; eleven tests
- `backend/tests/api/conftest.py` - `STATIC_DIR` set to a missing directory in `client` and `frozen_client`

## Verification Results

| Check | Command | Result |
|---|---|---|
| Root test | `pytest tests/api/test_frontend.py::test_root_serves_index_html` | 1 passed |
| Frontend + errors | `pytest tests/api/test_frontend.py tests/api/test_errors.py` | 22 passed |
| Frontend file | `pytest tests/api/test_frontend.py` | 11 passed |
| Full suite | `pytest -q --deselect tests/services/test_valuation.py::test_latest_snapshot_matches_valuation` | 436 passed, 1 deselected, exit 0 |
| Ruff | `ruff check app/ tests/` | All checks passed |
| Collected count | `pytest --collect-only -q` | 437 (see Self-Check) |
| Market untouched | `git diff --stat <base>..HEAD -- backend/app/market backend/tests/market` | empty |
| Deps untouched | `git diff --stat <base>..HEAD -- backend/pyproject.toml backend/uv.lock` | empty |
| Live root | `curl http://127.0.0.1:8001/` | `FinAlly` |
| Live deep path | `curl http://127.0.0.1:8001/x/y` | `FinAlly` |
| Live unknown API | `curl http://127.0.0.1:8001/api/nope` | `{"error":"not_found","detail":"Not Found"}` |
| Port 8001 after stop | `netstat -ano` listener count | 0 |
| Tracked secrets | `git ls-files .env`, `git ls-files NUL` | both empty |

### Mutation check on the traversal guard

I removed the `candidate.is_relative_to(root)` condition and ran `test_traversal_returns_index_not_secret`. It failed, so the test does exercise the containment check. I then restored the line; `frontend.py` matches the committed version.

## Deviations from Plan

**1. [Rule 3 - Blocking] Test helper `mkdir` conflicted with a test that pre-creates the static directory**
- **Found during:** Task 2
- **Issue:** `static_client` called `static.mkdir()`, which raises when `test_existing_file_served_exactly` has already created that directory.
- **Fix:** `static.mkdir(exist_ok=True)`.
- **Files modified:** `backend/tests/api/test_frontend.py`
- **Commit:** `20d45bb`

**2. [Deviation - Verification method] Raw-path traversal probe not run**
- **Found during:** Task 2
- **Issue:** The plan's traversal coverage depends on the path reaching the handler unnormalised. I planned an ad-hoc raw-ASGI probe to confirm this. The execution environment's auto-mode classifier denied that script, so I did not run it.
- **Substitute:** The suite's traversal test (`%2e%2e/secret.txt`) passes, and the containment-check mutation described above makes it fail. The test therefore does exercise the guard. Whether httpx leaves `%2e%2e` unnormalised has not been independently confirmed.
- **Files modified:** none
- **Commit:** none

No other deviations. Rule 4 was not triggered.

## Auth Gates

None.

## Known Stubs

None.

## Threat Flags

None. The file branch is the only new filesystem read, and it is covered by the T-05-03 containment check and test.

## Deferred Issues

- Pre-existing flaky test `tests/services/test_valuation.py::test_latest_snapshot_matches_valuation` is deselected as the plan requires. It was not investigated.

## Self-Check: FAILED

Failed claim: the plan's collected-count criterion (`EXPECT==355`).
- Measured: 437 tests collected after this plan, and 426 before it (`--ignore tests/api/test_frontend.py`).
- The plan's HEAD baseline of 344 does not match the measured pre-plan count of 426. The target of 355 was therefore built on a stale baseline. The plan's own arithmetic holds: 426 + 11 new tests = 437.
- The change itself is correct; only the stated number is wrong. The orchestrator or planner should correct the expected count.

All other claims were checked against command output in the Verification Results table above: files exist, the three commits are present on `finally-gsd`, the eleven test count is correct, ruff and the suite pass, and the live check and port cleanup were confirmed.

## Next Phase Readiness

Plan 05-08 produces `frontend/out`. Once it exists, `static_dir()` will find it by default; no change to this plan is needed.
