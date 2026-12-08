---
phase: 01-backend-skeleton-and-database
plan: 03
subsystem: api
tags: [fastapi, lifespan, sqlite, health, pytest, uvicorn]
requires:
  - phase: 01-backend-skeleton-and-database
    provides: "Plan 01-02 Python 3.12 pin and hardened Database layer"
provides:
  - "Ten health, lifespan, startup, logging and failure-path tests in backend/tests/api/test_health.py"
  - "Backend README with Phase 1 structure, run command, DB_PATH and Python 3.12 pin"
  - "Proven startup contract: DB_PATH honoured, cache and source on app.state, health is the only /api route"
affects: [phase-2]
status: complete
requirements-completed: [FOUND-02, FOUND-03, FOUND-04, TEST-01]
actuals:
  tokens: 1595
  tasks: 3
  commits: 3
plan_head_before: 7ee294babf0e45d5ca24293eccd2b7f0cd4b8663
plan_head_after: 67504cfe28de57a96781eefaea1c98f5995cdeae
tech-stack:
  added: []
  patterns:
    - "Failure-path test swaps the market source factory via monkeypatch so no network or simulator work runs"
    - "Mutation check: remove a guard, confirm the test fails, restore the file from git"
key-files:
  created: []
  modified:
    - backend/tests/api/test_health.py
    - backend/README.md
key-decisions:
  - "Plan 01-03 adds tests and docs only; app/, app/market and tests/market are unchanged"
coverage:
  - id: D1
    description: "GET /api/health returns 200 {status: ok}; health is the only /api route; 20 concurrent requests all succeed"
    requirement: FOUND-02
    verification:
      - kind: unit
        ref: "backend/tests/api/test_health.py#test_health"
        status: pass
      - kind: unit
        ref: "backend/tests/api/test_health.py#test_exactly_one_api_route"
        status: pass
      - kind: unit
        ref: "backend/tests/api/test_health.py#test_concurrent_health_requests"
        status: pass
    human_judgment: false
  - id: D2
    description: "Database file created at DB_PATH including missing parent folders"
    requirement: FOUND-03
    verification:
      - kind: unit
        ref: "backend/tests/api/test_health.py#test_db_created_at_db_path"
        status: pass
      - kind: unit
        ref: "backend/tests/api/test_health.py#test_lifespan_creates_db_and_tracks_tickers"
        status: pass
    human_judgment: false
  - id: D3
    description: "Lifespan creates cache and source on app.state; simulator tracks ten tickers; empty watchlist starts with zero; startup log names the source"
    requirement: FOUND-04
    verification:
      - kind: unit
        ref: "backend/tests/api/test_health.py#test_lifespan_creates_cache_and_source"
        status: pass
      - kind: unit
        ref: "backend/tests/api/test_health.py#test_startup_log_names_simulator"
        status: pass
      - kind: unit
        ref: "backend/tests/api/test_health.py#test_empty_watchlist_starts_with_no_tickers"
        status: pass
      - kind: unit
        ref: "backend/tests/api/test_health.py#test_massive_source_logged_without_key"
        status: pass
      - kind: unit
        ref: "backend/tests/api/test_health.py#test_failed_start_closes_database"
        status: pass
    human_judgment: false
  - id: D4
    description: "Full gate: 209 passed, 188 market passed, ruff clean, uv lock consistent, app/market and tests/market unchanged, live uvicorn smoke answers ok and shuts down through the lifespan"
    requirement: TEST-01
    verification:
      - kind: other
        ref: "uv run --extra dev pytest -q; pytest tests/market; ruff check app/ tests/; uv lock --check; live uvicorn smoke (FINAL-OK)"
        status: pass
    human_judgment: false
duration: 15min
completed: 2026-11-18
---

# Phase 1 Plan 03: Startup contract tests, failure path and Phase 1 gate Summary

**Ten health and lifespan tests prove the Phase 1 startup contract, including a failed-start path whose test fails when the database close is removed; the full gate passes at 209 tests with a live uvicorn smoke run.**

## Performance

- **Duration:** 15 min
- **Tasks:** 3
- **Files modified:** 2 (both modified, none created)

## Accomplishments

- `test_health.py` grew from 1 to 10 tests, all passing. Ruff is clean on `tests/api/`.
- Mutation check: removing `db.close()` from the lifespan `finally` block makes `test_failed_start_closes_database` fail with `Failed: DID NOT RAISE <class 'sqlite3.ProgrammingError'>`. `backend/app/main.py` was restored with `git checkout` and `git diff --quiet` exits 0.
- Backend README documents the server run command (`uv run uvicorn app.main:app --port 8000`), the single-worker constraint, `DB_PATH` with its default and parent-folder creation, the Python 3.12 pin, and the `tests/api` and `tests/db` folders. It is 68 lines.
- Final gate: `pytest -q` 209 passed; `pytest tests/market` 188 passed; `ruff check app/ tests/` clean; `uv lock --check` exit 0; `git diff` on `app/market` and `tests/market` empty.
- Live smoke: a real uvicorn process started from `backend/` answered `GET /api/health` with `{"status":"ok"}`, logged `Market data source: GBM simulator` and `Simulator started with 10 tickers`, then exited via `--limit-max-requests 1` with `Application shutdown complete`. The smoke database and its log and JSON files were deleted afterwards.

## Task Commits

1. **Task 1: Lifespan, startup log, DB_PATH and single-route contract (tracer)** - `f3a9fe3` (test)
2. **Task 2: Massive key logging, failed start, empty watchlist and concurrent health** - `fbae9f5` (test)
3. **Task 3: Backend README and final gate** - `67504cf` (docs)

**Plan metadata:** committed with this SUMMARY (docs: complete plan)

## Files Created/Modified

- `backend/tests/api/test_health.py` - 10 tests: health, lifespan DB and tickers, cache and source on app.state, startup log, DB_PATH with nested folders, single /api route, Massive key logging, failed start closes DB, empty watchlist, concurrent health
- `backend/README.md` - Structure entries for app and tests, Running the Server section, Python 3.12 note, DB_PATH env var

## Decisions Made

- Plan 01-03 is tests and docs only. `app/`, `app/market` and `tests/market` are unchanged, so the lifespan written in Plan 01-01 is what the tests prove.

## Deviations from Plan

None - plan executed as written. Two notes that are not deviations:

- The README Structure bullets for `api/` and `db/` carry the run path (`pytest tests/api`, `pytest tests/db`) so the folder names match the acceptance grep. This is wording only.
- Git printed CRLF-conversion warnings on commit for the edited files. Content is unaffected.

## Issues Encountered

None. The mutation check failed on the expected assertion first time, and the restore left no diff.

## Known Stubs

None.

## Threat Flags

None. No new endpoints or trust-boundary surface. T-01-09 (Massive key in logs) is covered by `test_massive_source_logged_without_key`; T-01-10 (connection left open after failed start) by `test_failed_start_closes_database` and the mutation check; T-01-13 (extra /api routes) by `test_exactly_one_api_route`.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 1 requirements FOUND-02, FOUND-03, FOUND-04 and TEST-01 are proven by tests and the live smoke run.
- The top-level `README.md` has uncommitted edits from before this plan. This plan did not touch it; review it before pushing the Phase 1 commits.
- The untracked `NUL` file in the repo root was not staged or touched.

## Self-Check: PASSED

- `backend/tests/api/test_health.py` and `backend/README.md` present and modified as described
- Commits f3a9fe3, fbae9f5 and 67504cf are ancestors of HEAD; measured count from the plan ledger is 3 (`git rev-list --count 7ee294b..HEAD`)
- Gate: 209 passed, 188 market passed, ruff clean, lock consistent, market diff empty, FINAL-OK from the live smoke

---
*Phase: 01-backend-skeleton-and-database*
*Completed: 2026-11-18*
