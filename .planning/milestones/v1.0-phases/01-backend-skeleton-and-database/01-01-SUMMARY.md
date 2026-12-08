---
phase: 01-backend-skeleton-and-database
plan: 01
subsystem: api
tags: [fastapi, lifespan, sqlite, health, pytest]
requires: []
provides:
  - Health-only FastAPI app (GET /api/health is the only route)
  - Lifespan that creates PriceCache and market source on app.state, opens the database, starts the source, and stops source and closes database in a finally block
  - wanted_tickers query (watchlist union positions)
  - prior-impl/ folder (gitignored) holding Phase 2-6 code and pre-trim originals
affects: [01-02, 01-03, phase-2]
status: complete
requirements-completed: [FOUND-02, FOUND-03, FOUND-04]
actuals:
  tokens: 3302
  tasks: 3
  commits: 2
plan_head_before: 1fe703005fe2b1ff62f53d9b3afdc437abe0850e
plan_head_after: ee3fa27722dcb8fef4a8940fc817d82ed833e489
tech-stack:
  added: []
  patterns:
    - "Lifespan owns cache and source; create_app only builds the app and mounts routers"
    - "try/finally in lifespan so a failed start still releases resources"
key-files:
  created:
    - backend/tests/api/test_health.py
  modified:
    - backend/app/main.py
    - backend/app/config.py
    - backend/app/services/tracking.py
    - backend/app/routes/health.py
    - backend/tests/conftest.py
    - backend/tests/api/conftest.py
    - .gitignore
key-decisions:
  - "Decision D2: lifespan, not create_app, creates the cache and market source (FOUND-04 as written)"
  - "Phase 2-6 code moved, not deleted, into gitignored prior-impl/ with mirrored paths"
coverage:
  - id: D1
    description: "GET /api/health returns 200 {status: ok} from a real uvicorn start; startup log names the GBM simulator; process shuts down cleanly"
    requirement: FOUND-02
    verification:
      - kind: integration
        ref: "Task 1 smoke command (TRACER-OK)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Lifespan builds cache and source, opens database, and releases both in finally"
    requirement: FOUND-04
    verification:
      - kind: unit
        ref: "backend/tests/api/test_health.py#test_health"
        status: pass
    human_judgment: false
  - id: D3
    description: "No Phase 2-6 module imported or collected; market tests untouched"
    requirement: FOUND-03
    verification:
      - kind: other
        ref: "uv run --extra dev pytest -q (192 passed); ruff check app/ tests/"
        status: pass
    human_judgment: false
---

# Phase 1 Plan 01: Health-only app with try/finally lifespan Summary

Trimmed the running app to the Phase 1 slice: `GET /api/health` is the only route, and the lifespan creates the price cache and market source, opens SQLite, starts the source on the watchlist and position tickers, and always stops the source and closes the database in a finally block.

## Accomplishments

- `backend/app/main.py` rewritten to 40 lines: health router plus lifespan with try/finally. Real uvicorn start confirmed 200 `{"status":"ok"}`, log line `Market data source: GBM simulator`, DB file created at `DB_PATH`, clean shutdown after one request.
- `config.py` and `services/tracking.py` trimmed (static_dir, llm_mock, sync_tracked removed); health docstring reworded.
- Tests reworked: autouse `no_massive_key` fixture, `test_health` in its own file, API client fixture simplified.
- 14 Phase 2-6 application modules and 3 Phase 2-6 test modules moved into `prior-impl/` (18 `.py` files under `prior-impl/backend/app`, including 4 pre-trim copies). `prior-impl/` is gitignored.
- Suite: 192 passed (188 market, 3 database, 1 health). Ruff clean. `backend/app/market` and `backend/tests/market` unchanged.

## Task Commits

| Task | Name | Commit |
|------|------|--------|
| 1 | Health slice through trimmed app (tracer) | 7096087 |
| 2 | Extract health test, rework fixtures, move API tests | ee3fa27 |
| 3 | Move Phase 2-6 app modules, full gate | no commit (files were untracked and are now ignored) |

## Deviations from Plan

None - plan executed exactly as written.

Notes: Task 1 staging also committed the previously untracked keep-list files (db package, routes/services `__init__.py`) and the pre-existing local-data block in `.gitignore`, as the plan specified. `backend/pyproject.toml` and `backend/uv.lock` were deliberately not staged (Plan 01-02 owns them), so these commits are correct in the working tree but not self-contained in history.

## Known Stubs

None.

## Threat Flags

None. No new endpoints, auth paths or trust-boundary surface beyond the planned health route.

## Self-Check: PASSED

- backend/app/main.py, backend/tests/api/test_health.py, prior-impl/backend/app/errors.py: present
- Commits 7096087 and ee3fa27 are ancestors of HEAD
- Tracer smoke run: TRACER-OK; Task 3 gate: MOVE-OK; pytest 192 passed; ruff clean
