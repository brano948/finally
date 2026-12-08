---
phase: 01-backend-skeleton-and-database
verified: 2026-11-18T22:30:00Z
status: passed
score: 4/4 roadmap success criteria verified (13/13 plan truths verified, 1 with a warning)
covered_files:
  - .planning/phases/01-backend-skeleton-and-database/01-01-PLAN.md
  - .planning/phases/01-backend-skeleton-and-database/01-01-SUMMARY.md
  - .planning/phases/01-backend-skeleton-and-database/01-02-PLAN.md
  - .planning/phases/01-backend-skeleton-and-database/01-02-SUMMARY.md
  - .planning/phases/01-backend-skeleton-and-database/01-03-PLAN.md
  - .planning/phases/01-backend-skeleton-and-database/01-03-SUMMARY.md
  - backend/README.md
  - backend/app/config.py
  - backend/app/db/database.py
  - backend/app/db/schema.sql
  - backend/app/main.py
  - backend/app/routes/health.py
  - backend/app/services/tracking.py
  - backend/pyproject.toml
  - backend/tests/api/conftest.py
  - backend/tests/api/test_health.py
  - backend/tests/conftest.py
  - backend/tests/db/test_database.py
covered_digest: "v4:sha256:3543877085fdc2d191c308e8dc0bce330904ccd9f99952e6a95d7f18aea1118e"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 1: Backend Skeleton and Database Verification Report

**Phase Goal:** A runnable FastAPI backend that creates and seeds its SQLite database on first start, starts the market data source, and reports healthy
**Verified:** 2026-11-18
**Status:** passed (2 non-blocking warnings)
**Re-verification:** No, initial verification

I did not rely on the SUMMARY files. I read the code, re-ran the gates, and started real uvicorn processes against temporary database files.

## Goal Achievement

### Observable Truths (ROADMAP success criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | `uv run` starts the app, `GET /api/health` returns 200 `{"status":"ok"}`, startup log names the active source | VERIFIED | Real `uv run uvicorn app.main:app` on a temp `DB_PATH` returned `{"status":"ok"}` with `200 OK`. The log shows `Market data source: GBM simulator` and `Simulator started with 10 tickers`. Shutdown went through the lifespan (`Simulator stopped`, `Application shutdown complete`). `health.py` is a real handler. Massive naming is covered by `test_massive_source_logged_without_key`, which asserts "Massive API" is logged and the key value is absent. The live run exercised only the simulator. |
| 2 | No `finally.db` creates the file with 6 tables, one $10,000 profile and ten default tickers; restarting leaves every row count unchanged | VERIFIED | Live start on a fresh path created the file with users_profile=1 (cash 10000.0, user_id 'default'), watchlist=10, and 0 rows in the other four tables. A second live start on the same file, after I inserted a position, left users_profile=1, watchlist=10 and positions=1. Unit tests: `test_creates_all_tables`, `test_restart_keeps_every_row_count` (compares all six counts across close, reopen and init), `test_init_seeds_empty_tables`. |
| 3 | The database rejects a duplicate `(user_id, ticker)` on `watchlist` and `positions`, and every table has `user_id` defaulting to `"default"` | VERIFIED | `schema.sql` has `UNIQUE (user_id, ticker)` on both tables and `user_id TEXT NOT NULL DEFAULT 'default'` on all six, including `users_profile`. Tests: `test_database_rejects_duplicate_watchlist_ticker` and `..._positions_ticker` expect `sqlite3.IntegrityError` for the same user and allow another user. `test_user_id_defaults_on_all_six_tables` reads `PRAGMA table_info`. |
| 4 | `pytest` and `ruff check app/ tests/` pass, including the health test, a fresh-DB seed test and the market tests | VERIFIED | `uv run --extra dev pytest -q` gives 212 passed. `pytest tests/market` gives 188 passed. `ruff check app/ tests/` gives "All checks passed". `uv lock --check` is clean. Collected tests outside market are exactly 10 in `tests/api` and 14 in `tests/db`. `tests/llm` and `tests/services` hold only stale `__pycache__` and are not collected. |

**Score:** 4/4 roadmap truths verified, 0 behavior-unverified.

### Plan-level truths (01-01, 01-02, 01-03 must_haves)

| Truth | Status | Evidence |
|-------|--------|----------|
| Health is the only `/api` route | VERIFIED | `main.py` mounts only `health.router`. `test_exactly_one_api_route` passes. |
| Lifespan creates cache and source on `app.state`, opens DB, inits, starts source on the sorted union of watchlist and positions | VERIFIED | `main.py` lines 19-31. `wanted_tickers` uses a parameterised UNION query. `test_lifespan_creates_cache_and_source` and `test_lifespan_creates_db_and_tracks_tickers` pass. |
| Source stop and DB close run in `finally` when the source start raises | VERIFIED | `test_failed_start_closes_database` asserts both the reader and writer connections are closed. |
| Source stop and DB close run in `finally` "when startup raises" (plan 01-01 wording) | VERIFIED for `source.start()`; WARNING for `db.init()` | `db.init()` sits before the `try`. See Warning W-1. |
| `DB_PATH` selects the file; the default is `db/finally.db` under the root; parent folders are created | VERIFIED | `config.db_path()`. `Database.__init__` calls `mkdir(parents=True)`. `test_db_created_at_db_path` uses a nested path. |
| Phase 2-6 code is not imported or collected, and is preserved in gitignored `prior-impl/` | VERIFIED | `prior-impl/` holds 22 `.py` files (18 app, 4 test). `git check-ignore` confirms the ignore rule. `app/` has only config, db, main, routes/health and services/tracking besides `market/`. |
| `app/market` and `tests/market` unchanged | VERIFIED | `git diff HEAD` and `git status` on both paths are empty. |
| Python 3.12 pinned; unused `anthropic` SDK removed; lock consistent | VERIFIED | `.python-version` is `3.12`. `uv run python --version` gives 3.12.14. `grep anthropic` in `pyproject.toml` and `uv.lock` finds nothing. `uv lock --check` passes. |
| Failed seed rolls back with no open transaction, and the next init seeds cleanly | VERIFIED | `seed()` wraps BEGIN/COMMIT in try/except BaseException with an `in_transaction`-guarded rollback. `test_failed_seed_rolls_back_and_next_init_recovers` passes. |
| Concurrent writers serialise on one write lock | VERIFIED | `asyncio.Lock` in `write()`. `test_concurrent_writers_serialise` runs 20 interleaved read-modify-write blocks and expects exactly +20. |
| Review fixes: COMMIT inside try with guarded rollback; separate WAL reader | VERIFIED | `database.py` lines 36-39 and 88-100. Tests: `test_write_recovers_after_commit_failure`, `test_write_keeps_original_error_when_sqlite_already_rolled_back`, `test_reads_ignore_uncommitted_write_in_flight`. |
| Autocommit connection with explicit BEGIN/COMMIT/ROLLBACK | VERIFIED | `sqlite3.connect(..., autocommit=True)`. |
| README documents run command, `DB_PATH`, Python 3.12 and test folders | VERIFIED | `backend/README.md` contains all four. |

### Required Artifacts

| Artifact | Status | Details |
|----------|--------|---------|
| `backend/app/main.py` | VERIFIED | 40 lines, real lifespan, wired to config, Database, market factory, health router and tracking. |
| `backend/app/config.py` | VERIFIED | `db_path`, `DEFAULT_USER`, `DEFAULT_TICKERS`, `STARTING_CASH`. Used by `database.py` and `tracking.py`. |
| `backend/app/db/database.py` | VERIFIED | Substantive. Used by `main.py`, `tracking.py` and the tests. |
| `backend/app/db/schema.sql` | VERIFIED | Six `CREATE TABLE IF NOT EXISTS` statements. Read at import and run by `init()` through `executescript`. |
| `backend/app/routes/health.py` | VERIFIED | Real handler returning `{"status": "ok"}`, mounted in `create_app`. |
| `backend/app/services/tracking.py` | VERIFIED | Called by the lifespan, with data flowing from SQLite to the source's ticker list (live run: 10 tickers). |
| `backend/tests/api/test_health.py`, `tests/db/test_database.py` | VERIFIED | 10 and 14 tests, all passing and asserting real behaviour. |
| `backend/.python-version`, `pyproject.toml`, `uv.lock` | VERIFIED | See the plan-level truths above. |

### Key Link Verification

| From | To | Status |
|------|----|--------|
| `database.py` to `schema.sql` | WIRED (`SCHEMA` read at import; `init()` runs `executescript(SCHEMA)`) |
| `database.py` to `config.py` | WIRED (`DEFAULT_USER`, `DEFAULT_TICKERS` and `STARTING_CASH` used by `seed`) |
| `main.py` to `Database` | WIRED (`Database(db_path())`, `init()`, `close()` in `finally`) |
| `main.py` to `market/factory.py` | WIRED (`create_market_data_source(cache)`; the factory logs the source name) |
| `main.py` to `tracking.wanted_tickers` | WIRED (live run started the simulator with 10 tickers from the database) |

### Requirements Coverage

| Requirement | Status | Evidence |
|-------------|--------|----------|
| FOUND-01 (uv project, Python 3.12, `uv.lock`) | SATISFIED | `.python-version` pin, lock check, runs under `uv run`. |
| FOUND-02 (health 200 `{"status":"ok"}`) | SATISFIED | Live run and `test_health`. |
| FOUND-03 (configurable SQLite path) | SATISFIED | `DB_PATH` tested; the live run honoured it. |
| FOUND-04 (lifespan creates cache, starts source, logs source) | SATISFIED | Live run and tests. The Massive branch is covered at factory level only. |
| DB-01 (create missing tables, no migration step) | SATISFIED | `executescript` with `IF NOT EXISTS`. |
| DB-02 (seed profile and ten tickers) | SATISFIED | Live DB inspected. |
| DB-03 (restart does not re-seed or duplicate) | SATISFIED | Live double start plus unit test. |
| DB-04 (`user_id` default, UNIQUE, `DEFAULT_USER` only) | SATISFIED | Schema and tests. The only `"default"` literal in `app/` outside `market` is `config.DEFAULT_USER`. |
| DB-05 (single write lock) | SATISFIED | `asyncio.Lock` in `write()`, plus the concurrency test. |
| TEST-01 (pytest and ruff green; health and seed tests) | SATISFIED | 212 passed, ruff clean. |

No orphaned requirements. FOUND-05 is mapped to Phase 2 and correctly excluded.

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Full suite | `cd backend && uv run --extra dev pytest -q` | 212 passed | PASS |
| Market tests only | `pytest tests/market -q` | 188 passed | PASS |
| Lint | `ruff check app/ tests/` | All checks passed | PASS |
| Lock | `uv lock --check` | Resolved 39 packages, exit 0 | PASS |
| Live start, fresh DB | `uv run uvicorn app.main:app --port 8765 --limit-max-requests 1` | 200 `{"status":"ok"}`, DB seeded 1/10/0/0/0/0, clean shutdown | PASS |
| Live restart, same DB | Second start after inserting a position | Counts unchanged (1/10/1/0/0/0), cash still 10000.0 | PASS |
| Normal shutdown closes both connections | In-process `TestClient`, then probe `db.query` and `db.conn.execute` | Both raise `ProgrammingError` | PASS |

### Probe Execution

SKIPPED. No probe scripts are declared by the phase or present under `scripts/*/tests/`.

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|----------|------|--------|-----------|--------|
| Lifespan source tickers | `wanted_tickers(db)` | SQLite UNION query over `watchlist` and `positions` | Yes. The live run started with 10 tickers. `test_empty_watchlist_starts_with_no_tickers` confirms 0 when the table is empty. | FLOWING |

### Anti-Patterns Found

No `TBD`, `FIXME`, `XXX`, `TODO`, `HACK` or `PLACEHOLDER` markers in any Phase 1 file. There are no stubs, hardcoded empty returns or console-only handlers. SQL uses `?` placeholders. The only f-string SQL is in the tests, built from the fixed `TABLES` constant.

### Warnings (non-blocking)

**W-1. A failed `db.init()` leaks both SQLite connections.** `main.py` runs `db.init()` before the `try`, so the `finally` that closes the database never runs. I confirmed this with an in-process check: `init()` raised, and the write connection was still open afterwards. This partly contradicts plan 01-01's truth "source stop and database close run in a finally block, so both run when startup raises". It holds for a `source.start()` failure, which is the case the test covers. It does not hold for an `init()` failure. This matches review item IN-02 (still `open`) and the security advisory. The impact is low, since the process exits on a failed start. The phase goal is unaffected, so this is not a gap. The fix is to move `db.init()` inside the `try`, or to wrap `Database.__init__` and `init`. It is worth doing before Phase 2 builds on the lifespan.

**W-2. The open review info items are not triaged** (IN-01, IN-03 to IN-07 are still `open` in `01-REVIEW-DISPOSITION.md`). Relevant to later phases:
- IN-04: the schema has no CHECK constraints. Add them before real data exists, because `IF NOT EXISTS` will not alter existing tables. Phase 2 trade rules would benefit.
- IN-06: `test_exactly_one_api_route` will fail as soon as Phase 2 adds a route. It must be rewritten then.
- IN-01: an empty `DB_PATH=` in an env file gives an unhelpful failure.
- IN-07: the `backend/README.md` line about `config.py` ("Settings read from .env (DB_PATH, DEFAULT_USER, ...)") overstates it. Only `DB_PATH` comes from the environment.

Also noted:
- `01-VALIDATION.md` still has `status: draft` and `nyquist_compliant: false`. Validation bookkeeping was never closed, but every requirement it maps has a passing test.
- `01-SECURITY.md` lists three low-severity items as open (T-01-02, T-01-12, T-01-SC for 01-02). They are non-blocking, and T-01-02 depends on untracked Phase 7 files.
- A stray untracked `NUL` file sits in the repo root. Delete it and do not commit it.
- Plan 01-01 left `pyproject.toml` and `uv.lock` unstaged, so the early commits are not self-contained in history. The final working tree is consistent.

### Human Verification Required

None. Every behaviour in scope was checked programmatically, including live server starts.

### Gaps Summary

No gaps. The phase goal is met: the FastAPI app on uv starts the market source and serves `GET /api/health`. It creates and seeds the six-table SQLite database on first start, and a restart is idempotent. The database enforces the `(user_id, ticker)` uniqueness and the `user_id` default. The pytest and ruff gates are green at 212 tests. W-1 and W-2 are recommended follow-ups and do not block Phase 2.

---

_Verified: 2026-11-18_
_Verifier: Claude (gsd-verifier)_
