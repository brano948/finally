---
phase: 02-portfolio-trading-and-snapshots
plan: 03
subsystem: api
tags: [fastapi, lifespan, asyncio, sqlite, snapshots, pytest]

requires:
  - phase: 02-portfolio-trading-and-snapshots
    provides: record_snapshot from plan 02-01 and the read path from plan 02-02
provides:
  - snapshots.snapshot_loop and INTERVAL_SECONDS (30)
  - Lifespan that starts the snapshot task after the market source and shuts down task, source, database in that order
  - frozen_client that waits for the startup row and disables the 30 second tick
  - Loop, shutdown ordering, failed init and failed start tests
affects: [03 watchlist and reset, 04 SSE, 05 frontend P&L chart]

actuals:
  tokens: 2850
  tasks: 3
  commits: 3
plan_head_before: 731ac1e03634bd27d2dd4032f13bd90947b08d7c
plan_head_after: f4f6caa798bb7f7b78955e9212d8d46b1ffbcfd9

tech-stack:
  added: []
  patterns:
    - "Background task owned by the lifespan: created after source.start, cancelled and awaited in finally before source.stop and db.close"
    - "Interval read from the module attribute at lifespan start, so tests monkeypatch it before the client starts"
    - "db.init inside the try clause so a failed init still stops the source and closes the database"

key-files:
  created:
    - backend/app/services/snapshots.py
    - backend/tests/api/test_shutdown.py
    - backend/tests/services/test_snapshots.py
  modified:
    - backend/app/main.py
    - backend/tests/api/conftest.py

key-decisions:
  - "Snapshot loop records first and sleeps second, so a startup row exists (assumption A3, reversible)"
  - "Loop catches Exception only, so CancelledError ends it and shutdown stays clean"
  - "frozen_client waits for the startup row and sets the interval to 3600.0 so snapshot count deltas stay exact (Pitfall 9)"

requirements-completed:
  - FOUND-05
  - SNAP-01

coverage:
  - id: D1
    description: "Lifespan writes a startup snapshot row and cancels the task at shutdown, closing the database afterwards"
    requirement: SNAP-01
    verification:
      - kind: integration
        ref: "backend/tests/api/test_shutdown.py#test_lifespan_runs_snapshot_task_end_to_end"
        status: pass
    human_judgment: false
  - id: D2
    description: "Loop writes rows at the interval, survives a failing snapshot, records cash with no positions, keeps recorded_at order, and uses 30 seconds"
    requirement: SNAP-01
    verification:
      - kind: unit
        ref: "backend/tests/services/test_snapshots.py#test_loop_survives_failing_snapshot"
        status: pass
      - kind: unit
        ref: "backend/tests/services/test_snapshots.py#test_interval_constant_is_30_seconds"
        status: pass
    human_judgment: false
  - id: D3
    description: "Shutdown stops the source only after the snapshot task is done; failed init or failed start still stops the source and closes the database"
    requirement: FOUND-05
    verification:
      - kind: integration
        ref: "backend/tests/api/test_shutdown.py#test_shutdown_stops_source_after_snapshot_task_done"
        status: pass
      - kind: integration
        ref: "backend/tests/api/test_shutdown.py#test_db_init_failure_stops_source_and_closes_db"
        status: pass
      - kind: integration
        ref: "backend/tests/api/test_shutdown.py#test_failed_source_start_creates_no_task_and_closes_db"
        status: pass
    human_judgment: false
  - id: D4
    description: "Clean shutdown of a real uvicorn process shows no traceback"
    requirement: FOUND-05
    human_judgment: true
    rationale: "Plan marks the uvicorn Ctrl+C check as manual before /gsd-verify-work; tests cover the lifespan through TestClient only"

duration: 12min
completed: 2026-11-19
status: complete
---

# Phase 2 Plan 03: Snapshot Loop and Lifespan Shutdown Summary

**A snapshot task wired into the FastAPI lifespan records a portfolio row at startup and every 30 seconds, and shutdown cancels it before the market source stops and the database closes.**

## Performance

- **Duration:** about 12 min
- **Tasks:** 3 (1 tracer, 2 auto)
- **Files:** 5 (3 created, 2 modified)
- **Commits:** 3 task commits

## Accomplishments

- Tracer: `snapshot_loop` in `app/services/snapshots.py` and the lifespan in `app/main.py`. The task is created after `source.start`, and `db.init` now sits inside the try clause. The full suite stayed green after the startup row landed (279 passed), so the exact-delta tests from plans 02-01 and 02-02 are still deterministic.
- `frozen_client` waits for the startup row and fixes the interval at 3600.0 seconds.
- Five loop tests: interval writes, failure survival with logging, empty portfolio equals cash, row ordering, 30 second constant.
- Four shutdown tests: ordering spy, failed `db.init`, failed source start (no task created), interval read at call time.
- Mutation evidence:
  - Loop catching `ValueError` instead of `Exception`: `test_loop_survives_failing_snapshot` failed (`1 failed, 4 deselected`, TimeoutError after the RuntimeError ended the loop).
  - `source.stop()` moved before the task cancel: `test_shutdown_stops_source_after_snapshot_task_done` failed with `assert False is True` (`1 failed, 1 passed, 3 deselected`).
  - `db.init()` moved above the try clause: `test_db_init_failure_stops_source_and_closes_db` failed with `KeyError: 'entered'` (`1 failed, 4 deselected`).
  - All three files restored with no diff.

## Task Commits

1. **Task 1: Snapshot loop wired into the lifespan (tracer)** - `0c6f963` (feat)
2. **Task 2: Snapshot loop unit tests** - `40315a9` (test)
3. **Task 3: Shutdown ordering spy and db init failure path** - `f4f6caa` (test)

## Verification

- Full suite: 288 passed (278 baseline + 1 + 5 + 4). Collected count matches.
- `tests/api` run three times in a row: 47 passed each time.
- Ruff clean on `app/` and `tests/`. `git diff` on `backend/app/market` and `backend/tests/market` empty.
- `tests/api/test_health.py::test_failed_start_closes_database` still passes unchanged.
- Not run: the manual uvicorn plus Ctrl+C shutdown check. The plan marks it manual, before `/gsd-verify-work`.

## Deviations from Plan

None - plan executed exactly as written.

**Total deviations:** 0.

Execution note: my first attempt to apply mutation 1 with a shell heredoc did not change the file, so that run showed 2 passed with no diff. I redid it with an edit and it failed as expected. No project file was affected.

## Assumptions carried

A3 (startup row, reversible), A7 (each snapshot is its own transaction through `record_snapshot`), A10 (tick timing not contractual; tests use 0.01 s with a 5 s deadline) took effect as written.

## Issues Encountered

None. Git printed LF-to-CRLF warnings on commit (Windows autocrlf), informational only.

## Known Stubs

None.

## Threat Flags

None. The surface matches the plan's threat model (T-02-12 to T-02-15). T-02-12 to T-02-14 are covered by the survival, ordering and failed init/start tests.

## Next Phase Readiness

Phase 2 plans are complete once this lands. Before verification, run the manual uvicorn start, one buy by curl, then Ctrl+C, and check the log shows application shutdown complete with no traceback.

## Self-Check: PASSED

`snapshots.py`, `test_shutdown.py` and `test_snapshots.py` exist, and commits 0c6f963, 40315a9 and f4f6caa are ancestors of HEAD. Acceptance criteria re-run: all three mutations failed their guards and left no diff, ruff is clean, and the market directories are unchanged.
