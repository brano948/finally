---
phase: 01-backend-skeleton-and-database
plan: 02
subsystem: database
tags: [sqlite, uv, python-3.12, pytest, autocommit]
requires:
  - phase: 01-backend-skeleton-and-database
    provides: "Plan 01-01 health-only app, lifespan and Database layer"
provides:
  - "Python 3.12 pin for uv (backend/.python-version)"
  - "pyproject.toml and uv.lock without the unused LLM SDK; no pinned framework version moved"
  - "Database with sqlite3 autocommit connection and a seed that rolls back on error"
  - "user_id TEXT NOT NULL DEFAULT 'default' on all six tables (decision D1)"
  - "11 database tests covering DB-01 to DB-05"
affects: [01-03, phase-2, phase-6]
status: complete
requirements-completed: [FOUND-01, DB-01, DB-02, DB-03, DB-04, DB-05, TEST-01]
actuals:
  tokens: 3454
  tasks: 3
  commits: 3
plan_head_before: 8cf8370500deea813d64535f322388c36d8c9132
plan_head_after: 6d205c5c35de07becb807ed9b3d72c2a2702711b
tech-stack:
  added: []
  patterns:
    - "sqlite3 autocommit=True with explicit BEGIN/COMMIT/ROLLBACK, wrapped as try/except BaseException/else in both write() and seed()"
    - "Tests build f-string SQL only from the TABLES constant"
key-files:
  created:
    - backend/.python-version
  modified:
    - backend/pyproject.toml
    - backend/uv.lock
    - backend/app/db/database.py
    - backend/app/db/schema.sql
    - backend/tests/db/test_database.py
key-decisions:
  - "Decision D1 (user-confirmed): users_profile gains user_id alongside its id primary key so DB-04 holds on every table"
  - "Phase 6 re-adds the LLM SDK with uv add and the package legitimacy audit"
coverage:
  - id: D1
    description: "uv runs the project on Python 3.12 with a consistent lock free of the unused SDK; fastapi, starlette, pytest, ruff, uvicorn locked versions unchanged"
    requirement: FOUND-01
    verification:
      - kind: other
        ref: "Task 1 verify command (PIN-OK); uv lock --check"
        status: pass
    human_judgment: false
  - id: D2
    description: "Fresh database gets six tables, one $10,000 profile and ten watchlist rows; restart and re-init leave all row counts unchanged"
    requirement: DB-01
    verification:
      - kind: unit
        ref: "backend/tests/db/test_database.py#test_creates_all_tables"
        status: pass
      - kind: unit
        ref: "backend/tests/db/test_database.py#test_init_seeds_empty_tables"
        status: pass
      - kind: unit
        ref: "backend/tests/db/test_database.py#test_restart_keeps_every_row_count"
        status: pass
    human_judgment: false
  - id: D3
    description: "Database rejects duplicate (user_id, ticker) rows on watchlist and positions and allows the same ticker for another user"
    requirement: DB-04
    verification:
      - kind: unit
        ref: "backend/tests/db/test_database.py#test_database_rejects_duplicate_watchlist_ticker"
        status: pass
      - kind: unit
        ref: "backend/tests/db/test_database.py#test_database_rejects_duplicate_positions_ticker"
        status: pass
      - kind: unit
        ref: "backend/tests/db/test_database.py#test_user_id_defaults_on_all_six_tables"
        status: pass
    human_judgment: false
  - id: D4
    description: "Concurrent writers are serialised by the write lock; a failed first seed rolls back and the next init seeds cleanly"
    requirement: DB-05
    verification:
      - kind: unit
        ref: "backend/tests/db/test_database.py#test_concurrent_writers_serialise"
        status: pass
      - kind: unit
        ref: "backend/tests/db/test_database.py#test_failed_seed_rolls_back_and_next_init_recovers"
        status: pass
    human_judgment: false
duration: 5min
completed: 2026-11-18
---

# Phase 1 Plan 02: Python 3.12 pin and hardened database layer Summary

**Python 3.12 pinned for uv, unused LLM SDK removed with no framework version moved, and the SQLite layer hardened with an autocommit connection, a rolling-back seed and user_id on all six tables, proven by 11 database tests (200 total).**

## Performance

- **Duration:** 5 min
- **Started:** 2026-11-18T19:48:49Z
- **Completed:** 2026-11-18T19:53:00Z
- **Tasks:** 3
- **Files modified:** 6 (1 created, 5 modified)

## Accomplishments

- `backend/.python-version` pins 3.12; `uv run python --version` prints 3.12.14. `uv remove` dropped the unused SDK and only its exclusive dependencies; fastapi 0.128.7, starlette 0.52.1, pytest 9.0.2, ruff 0.15.0 and uvicorn 0.40.0 are identical to before. `uv lock --check` passes.
- Tracer proof: a real database file created and reopened by two separate processes held 10 watchlist rows and 1 profile row (PIN-OK).
- Six new tests pass on the unmodified code (tables, restart row counts, UNIQUE on watchlist and positions, concurrent writers, empty-table seeding).
- Red-then-green: `test_user_id_defaults_on_all_six_tables` and `test_failed_seed_rolls_back_and_next_init_recovers` both failed first (no user_id on users_profile; transaction left open after a failed seed), then passed after three small edits.
- Suite: 200 passed (188 market, 11 database, 1 health). Ruff clean. `app/market` and `tests/market` unchanged.

## Task Commits

1. **Task 1: Pin Python 3.12, drop the unused SDK (tracer)** - `21c0e85` (chore)
2. **Task 2: Database tests for tables, restart, UNIQUE, concurrency and empty tables** - `dda9b94` (test)
3. **Task 3: Autocommit mode, rolling-back seed, user_id on users_profile** - `6d205c5` (fix)

**Plan metadata:** committed with this SUMMARY (docs: complete plan)

## Files Created/Modified

- `backend/.python-version` - single line `3.12`
- `backend/pyproject.toml` - dependency list without the unused LLM SDK; python-dotenv and httpx kept
- `backend/uv.lock` - lock consistent with pyproject.toml
- `backend/app/db/database.py` - `autocommit=True` connection; `seed()` wrapped with rollback on error
- `backend/app/db/schema.sql` - `user_id TEXT NOT NULL DEFAULT 'default'` on users_profile (all six tables now carry it)
- `backend/tests/db/test_database.py` - TABLES, counts, add_sample_rows, fresh_db, and 8 new tests

## Decisions Made

- Followed Decision D1 as specified: users_profile keeps `id` as primary key and gains `user_id`.
- Existing databases keep the old users_profile definition because DDL is `CREATE TABLE IF NOT EXISTS` with no migration; `db/` holds only `.gitkeep`, so nothing needs deleting here, but any older local `db/finally.db` must be deleted.

## Deviations from Plan

None - plan executed exactly as written.

Note: the Task 1 `uv.lock` and `pyproject.toml` commit also carried pre-existing uncommitted working-tree changes that Plan 01-01 deliberately left for this plan (python-dotenv and httpx entries, httpcore, and the idna 3.11 to 3.20 bump already present in the working tree before the removal). Diffing against a pre-removal backup showed `uv remove` itself changed only the removed SDK and its exclusive dependencies.

## Issues Encountered

None.

## Known Stubs

None.

## Threat Flags

None. No new endpoints or trust-boundary surface; T-01-05 to T-01-08 mitigations are covered by the new tests.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Ready for Plan 01-03. The database layer is verified for DB-01 to DB-05.
- Any older local `db/finally.db` must be deleted before running, since there is no schema migration.

## Self-Check: PASSED

- backend/.python-version, backend/app/db/database.py, backend/app/db/schema.sql, backend/tests/db/test_database.py present
- Commits 21c0e85, dda9b94 and 6d205c5 are ancestors of HEAD; measured count from the plan ledger is 3
- Task verifies: PIN-OK, DBTESTS-OK (198), HARDEN-OK (200); acceptance greps all met; market tests untouched; ruff clean

---
*Phase: 01-backend-skeleton-and-database*
*Completed: 2026-11-18*
