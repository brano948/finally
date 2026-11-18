# Phase 1: Backend Skeleton and Database - Research

**Researched:** 2026-11-18
**Domain:** FastAPI lifespan app + stdlib SQLite (sqlite3) on a uv project; brownfield (an uncommitted earlier implementation exists)
**Confidence:** HIGH (the existing code was read and run this session; library guidance cross-checked against official docs and PyPI)

<user_constraints>
## User Constraints (from CONTEXT.md)

No CONTEXT.md exists for this phase. The user chose to plan from research and requirements only. The binding inputs are therefore the requirements and roadmap text below, `planning/PLAN.md` (the spec), and CLAUDE.md.

### Locked Decisions
- None from a discuss step. Treat the Phase 1 success criteria (ROADMAP.md) and FOUND-01..04, DB-01..05, TEST-01 (REQUIREMENTS.md) as locked.
- The market data layer in `backend/app/market/` is validated and MUST NOT be changed.
- Do not touch the stray `NUL` file at the repo root. Never use `git add -A`; stage by explicit path.

### Claude's Discretion
- Everything about how Phase 1 is structured, including whether to keep, rewrite or delete the earlier uncommitted code.

### Deferred Ideas (OUT OF SCOPE)
- Everything mapped to Phases 2-7: trading, portfolio, snapshots (FOUND-05, SNAP-*), the error contract (API-*), the watchlist and reset endpoints, SSE wiring, frontend and static serving, chat/LLM, Containerfile, scripts, E2E.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| FOUND-01 | uv project on Python 3.12, committed `uv.lock`, `uv run` / `uv add` | `pyproject.toml` already valid; Python 3.12 not installed locally (3.13.0 and 3.11.0 are), uv can download 3.12.14; recommend a `.python-version` pin (A1) |
| FOUND-02 | `GET /api/health` returns 200 `{"status": "ok"}` | `app/routes/health.py` correct; verified live with curl and by the existing test |
| FOUND-03 | Configurable SQLite path (`db/finally.db` local, `/app/db/finally.db` container) | `config.db_path()` reads `DB_PATH`, default `<repo>/db/finally.db`; works, verified |
| FOUND-04 | Lifespan creates price cache, starts source, tracks watchlist tickers, logs the source | Works (verified in the live log). Needs a tidier lifespan (try/finally) and a log-capture test |
| DB-01 | Create missing tables at startup, no migration step | `schema.sql` with `CREATE TABLE IF NOT EXISTS` run through `executescript`; correct |
| DB-02 | Seed one profile (10000.0) and ten watchlist tickers on an empty DB | `Database.seed()`; correct, tested |
| DB-03 | Restart does not re-seed or duplicate | Guard is "profile row exists"; verified (10 rows after a second `init()`) |
| DB-04 | `user_id` column defaulting to `"default"` on every table; UNIQUE (user_id, ticker) on watchlist and positions; `DEFAULT_USER` constant | UNIQUE verified at the DB level. Gap closed by decision D1: `users_profile` gains `user_id` NOT NULL DEFAULT 'default' alongside `id`, so all six tables carry it (Open Questions Q2) |
| DB-05 | All writes go through one write lock on the shared connection | `Database.write()` (asyncio.Lock + one transaction) exists; seed/init bypass it (acceptable at startup) |
| TEST-01 | `pytest` and `ruff check app/ tests/` pass; health test and fresh-DB seed test exist | Both commands pass today (214 passed, "All checks passed!"); health and seed tests exist but are thin against the success criteria |
</phase_requirements>

## Summary

An earlier implementation sits untracked in the working tree. The Phase 1 slice of it (config, `app/db/`, lifespan in `main.py`, the health route, the DB tests) is in good shape. I ran it this session. From `backend/`, `uv run --extra dev pytest -q` gave `214 passed in 8.77s` and `uv run --extra dev ruff check app/ tests/` gave `All checks passed!`. Starting `uv run uvicorn app.main:app` against a temp `DB_PATH` created the file, answered `GET /api/health` with `200 {"status":"ok"}`, and logged `INFO:app.market.factory:Market data source: GBM simulator` followed by `Simulator started with 10 tickers`. A direct sqlite probe showed the DB rejects a duplicate `(user_id, ticker)` (`UNIQUE constraint failed: watchlist.user_id, watchlist.ticker`) and that a restart leaves 10 watchlist rows.

The earlier code is not a clean Phase 1 starting point for three reasons. (1) `main.py` imports and wires Phase 2-6 code (`routes.portfolio/watchlist/chat`, `services/snapshots`, `llm/`, the static-frontend mount), so the app only works as a whole and Phase 1 cannot be committed or reviewed as a slice. (2) There are real gaps against the Phase 1 success criteria: `users_profile` has no `user_id` column, nothing tests the UNIQUE constraints, the `user_id` defaults or the startup log, and the lifespan has no `try/finally`. (3) Several small code-quality items (legacy sqlite transaction mode, `seed()` leaves a transaction open on error, `anthropic` in Phase 1 dependencies).

**Primary recommendation:** Rebuild Phase 1 as a thin slice. Keep `config.py` (trimmed), `app/db/` (minor hardening), `routes/health.py` and `services/tracking.py::wanted_tickers`. Rewrite `main.py` to health plus lifespan only. Move the Phase 2-6 code out of `app/` and `tests/` before closing Phase 1. Add the missing constraint, default, log and restart tests. Resolve the `users_profile.user_id` spec conflict first: decision D1 adds `user_id` to `users_profile` (Open Questions Q2).

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Health check | API / Backend | - | Plain FastAPI route |
| DB creation, schema, seed | Database / Storage | API / Backend (lifespan triggers it) | Schema is SQL in `app/db/schema.sql`; init runs once in lifespan |
| Write serialisation (DB-05) | API / Backend | Database / Storage | One asyncio lock around one shared sqlite connection and transaction |
| Market source start and ticker tracking | API / Backend | - | In-process background task; the in-memory price cache is why there is one worker |
| Config (DB path, `.env`) | API / Backend | - | Environment variables, `.env` read locally only |

## Standard Stack

### Core
| Library | Pinned floor / locked | Latest on PyPI | Purpose | Why Standard |
|---------|------------------------|----------------|---------|--------------|
| fastapi | `>=0.115.0` / 0.128.7 | 0.164.0 | App, lifespan, routes | Fixed by PLAN.md. `lifespan` is the recommended startup/shutdown API; `on_event` is deprecated [CITED: fastapi.tiangolo.com/advanced/events/] |
| uvicorn[standard] | `>=0.32.0` / 0.40.0 | 0.54.0 | ASGI server | Already in the lock; one worker (PLAN.md) |
| sqlite3 (stdlib) | Python 3.12+ | - | Database | Single user, one shared connection; no extra dependency. Do not add aiosqlite: the spec's single write lock and per-trade transaction are simpler with one stdlib connection |
| python-dotenv | `>=1.2.1` / 1.2.1 | 1.2.4 | Load `.env` for local runs | Spec: "The backend reads `.env` from the project root only for local runs" |
| numpy, massive | existing | - | Used by the validated market layer | Unchanged |

### Supporting (dev extra)
| Library | Locked | Latest | Purpose |
|---------|--------|--------|---------|
| pytest | 9.0.2 | 9.2.0 | Tests |
| pytest-asyncio | 1.3.0 | 1.5.0 | Async tests (`asyncio_mode = "auto"` already set) |
| httpx | 0.28.1 | 0.28.1 | Required by Starlette `TestClient` |
| ruff | 0.15.0 | 0.17.5 | Lint (`select = ["E","F","I","N","W"]`) |
| pytest-cov, rich | existing | - | Coverage, demo |

Latest versions: PyPI JSON queried this session [VERIFIED: pypi.org/pypi/<pkg>/json]. Locked versions: `git show HEAD:backend/uv.lock` (the committed lock) and `uv pip list`. The locked set is not the latest (starlette 0.52.1 locked vs 1.10.0 latest, a new major). Everything works on the locked set. Upgrading is an optional, gated step (see Open Questions Q3).

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| sqlite3 | aiosqlite | Extra dependency and a thread hop per query for no benefit at single-user scale; the existing code already runs blocking sqlite calls on the event loop deliberately (see CONCERNS.md) |
| `isolation_level=None` + manual `BEGIN` | `autocommit=True` + manual `BEGIN` | Same behaviour, non-legacy API (see Pattern 2) |

### Dependency changes for Phase 1
- Remove `anthropic>=2.10.0`. It is added in the working-tree diff (`git diff backend/pyproject.toml`) but nothing in Phase 1 uses it; it belongs to Phase 6. Use `uv remove anthropic`, which also rewrites `uv.lock`.
- Keep `python-dotenv>=1.2.1` (needed for the `.env` behaviour in FOUND-03/PLAN.md) and dev `httpx>=0.28.1` (needed by `TestClient`).
- No new package installs are needed in this phase: both kept additions are already in `uv.lock` and the venv.

**Installation:** none (`uv sync --extra dev` after `uv remove anthropic`). Always `uv run` / `uv add` / `uv remove`, never pip or python3.

## Package Legitimacy Audit

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| python-dotenv | PyPI | many years | not exposed by the seam | github.com/theskumar/python-dotenv | SUS (reason: `unknown-downloads` only) | Already locked and installed (1.2.1). Well-known package; verdict reflects missing download stats, not a red flag. No new install, so no checkpoint needed |
| httpx | PyPI | many years | not exposed by the seam | github.com/encode/httpx | SUS (reason: `unknown-downloads` only) | Same: already locked and installed, no new install |

**Packages removed due to SLOP verdict:** none.
**Packages flagged SUS:** python-dotenv, httpx (seam could not read PyPI download counts; both are long-established and already in the lock). Because nothing new is installed in this phase, the planner does not need a `checkpoint:human-verify` for them. If the planner chooses to add any new package, run `gsd-tools query package-legitimacy check --ecosystem pypi <pkg>` first.

## Architecture Patterns

### System Architecture Diagram

```
uv run uvicorn app.main:app (one worker)
        |
        v
app.config import  --> load_dotenv(<repo>/.env)   (local runs only; real env vars win)
        |
        v
create_app()
  |-- include_router(health)            GET /api/health -> {"status": "ok"}
        |
        v  ASGI lifespan startup
app.state.cache = PriceCache()          (in memory)
app.state.source = create_market_data_source(app.state.cache)   (reads MASSIVE_API_KEY, LOGS the chosen source)
Database(db_path()).init()
  |-- mkdir parent, sqlite3.connect
  |-- executescript(schema.sql)         CREATE TABLE IF NOT EXISTS x6
  |-- no profile row? -> BEGIN; insert profile + 10 watchlist rows; COMMIT
        |
        v
source.start(sorted(wanted_tickers(db)))   -> background task writes PriceCache
        |
   yield (serving)
        |
        v  shutdown
source.stop(); db.close()                  (finally block)
```

### Recommended Project Structure (Phase 1 only)
```
backend/
├── .python-version          # 3.12 (A1; see Open Questions)
├── pyproject.toml
├── app/
│   ├── main.py              # create_app + lifespan + module-level `app`
│   ├── config.py            # DEFAULT_USER, DEFAULT_TICKERS, STARTING_CASH, db_path()
│   ├── db/
│   │   ├── __init__.py
│   │   ├── database.py      # Database: connect, init, seed, query, write(), close
│   │   └── schema.sql
│   ├── routes/health.py
│   ├── services/tracking.py # wanted_tickers() only
│   └── market/              # UNCHANGED
└── tests/
    ├── conftest.py          # autouse: delenv MASSIVE_API_KEY
    ├── api/test_health.py   # health route, lifespan state, startup log
    ├── db/test_database.py  # tables, seed, restart counts, UNIQUE, defaults, write lock
    └── market/              # UNCHANGED
```

### Pattern 1: Lifespan with try/finally (FastAPI current guidance)
**What:** one `@asynccontextmanager` lifespan; code before `yield` is startup, after is shutdown [CITED: fastapi.tiangolo.com/advanced/events/]. Use `try/finally` so a failed `source.start` still closes the DB.
```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create the cache and source, open the database, start market data; always stop and close on exit."""
    app.state.cache = PriceCache()
    app.state.source = create_market_data_source(app.state.cache)
    db = Database(db_path())
    db.init()
    app.state.db = db
    try:
        await app.state.source.start(sorted(wanted_tickers(db)))
        yield
    finally:
        await app.state.source.stop()
        db.close()
```
In Phase 2 the snapshot task is cancelled and awaited inside this `finally` before `source.stop()` (FOUND-05).

### Pattern 2: sqlite3 transaction control for Python 3.12+
**What:** the current `database.py` uses `sqlite3.connect(path, check_same_thread=False, isolation_level=None)`. The docs state `isolation_level` "has no effect unless `Connection.autocommit` is set to `LEGACY_TRANSACTION_CONTROL` (the default)" and that PEP 249 `autocommit` was "Added in version 3.12" [CITED: docs.python.org/3/library/sqlite3.html]. For explicit `BEGIN`/`COMMIT`/`ROLLBACK` use `autocommit=True` (documented as SQLite's autocommit mode, so manual `BEGIN` controls the transaction). I probed this on the installed Python 3.13.0: with `sqlite3.connect(":memory:", autocommit=True, check_same_thread=False)`, `BEGIN` ... `ROLLBACK` left 0 rows, `BEGIN` ... `COMMIT` left 1 row, `in_transaction` was `False` afterwards, and `executescript` ran fine [VERIFIED: local probe]. This is a low-risk modernisation; the existing mode also works (tests pass), so it is optional polish, not a bug fix.

### Pattern 3: Test the real app through `TestClient` used as a context manager
`with TestClient(create_app()) as c:` runs the lifespan; without `with`, lifespan does not run and `app.state.db` is missing. The existing `tests/api/conftest.py` does this correctly and sets `DB_PATH` to `tmp_path`.

### Anti-Patterns to Avoid
- **Wiring later-phase routers into Phase 1 `main.py`:** makes the slice un-reviewable and un-committable on its own.
- **`git add -A`:** the repo has an untracked `NUL`; stage by path (`git add backend/app/db ...`).
- **String-built SQL with user input:** every query in the existing DB layer is parameterised; keep it that way.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Uniqueness of `(user_id, ticker)` | Application-level duplicate checks only | `UNIQUE (user_id, ticker)` in the schema | The success criterion demands the database itself rejects duplicates |
| Schema migrations | Migration tool | `CREATE TABLE IF NOT EXISTS` via `executescript` at startup | Spec: "No separate migration step" |
| `.env` parsing | Own parser | `python-dotenv` `load_dotenv` | Already a dependency |
| Test HTTP client | Manual ASGI calls | Starlette `TestClient` | Runs lifespan, sync API |
| Logging setup | Custom handler | `logging.basicConfig(level=logging.INFO)` | Verified to make `app.*` logs visible under uvicorn (see live log above) |

## Runtime State Inventory

Not a rename/refactor phase. Omitted. (One adjacent note: the planner should move, not silently delete, the Phase 2-6 code from the earlier attempt; see Open Questions Q1.)

## What Exists in the Working Tree (inspection results)

All paths are under `C:/!Data/260720_CURSOR/projects/finally/backend/`. "Phase" means the phase that owns the requirement.

| File | State | In Phase 1 scope? | Verdict |
|------|-------|-------------------|---------|
| `app/config.py` (28 lines) | Runs. `ROOT = Path(__file__).resolve().parents[2]`, `load_dotenv(ROOT / ".env")`, `DEFAULT_USER`, `DEFAULT_TICKERS`, `STARTING_CASH`, `db_path()`, plus `static_dir()` (Phase 5) and `llm_mock()` (Phase 6) | Mostly | KEEP; delete `static_dir`, `llm_mock` (later phases re-add) |
| `app/db/database.py` (85 lines), `app/db/schema.sql`, `app/db/__init__.py` | Runs; seed/idempotence/UNIQUE verified | Yes | KEEP with the edits listed under "Gaps and fixes" |
| `app/routes/health.py` (11 lines) | Correct | Yes | KEEP (docstring says "for Docker"; the project uses Podman, so reword) |
| `app/services/tracking.py` | `wanted_tickers(db)` is what the lifespan needs; `sync_tracked` is the Phase 3 watchlist add/remove glue | Partly | KEEP `wanted_tickers`; defer `sync_tracked` |
| `app/main.py` (72 lines) | Runs, but imports `routes.portfolio/watchlist/chat`, `services.snapshots`, `errors`, `RequestValidationError` handler, `mount_frontend` | Partly | REWRITE to health + lifespan only |
| `app/errors.py`, `app/services/{portfolio,pricing,snapshots,watchlist,chat,tickers}.py`, `app/routes/{portfolio,watchlist,chat}.py`, `app/llm/*` | Present | No (Phases 2, 3, 6) | MOVE OUT of `app/` (do not commit in Phase 1) |
| `tests/db/test_database.py` | 3 tests pass: seed, idempotent init, write rollback | Yes | KEEP and extend |
| `tests/api/conftest.py` | Correct fixture (real app, tmp DB, no `MASSIVE_API_KEY`) | Yes | KEEP |
| `tests/api/test_api.py`, `test_chat.py`, `test_stream.py` | Mixed Phase 2-6 tests; health test is buried in `test_api.py` | Mostly no | Extract `test_health` to `tests/api/test_health.py`; move the rest out with their code |
| `tests/conftest.py` | `event_loop_policy` fixture returning `asyncio.DefaultEventLoopPolicy()` | Yes | Replace with an autouse `delenv("MASSIVE_API_KEY")` fixture (see Pitfall 3) |
| `pyproject.toml` | Working-tree diff adds `anthropic>=2.10.0`, `python-dotenv>=1.2.1`, dev `httpx>=0.28.1` | Partly | Drop `anthropic` |
| `uv.lock` | Regenerated with those additions (232 lines added) | - | Re-lock after dropping `anthropic`; commit with `pyproject.toml` |

Other repo state relevant to Phase 1: `.gitignore` already ignores `.env` (`.gitignore:138`), `db/*.db` (`.gitignore:210`) and `backend/.coverage` (`.gitignore:43`); `.env.example` is tracked; `db/.gitkeep` exists but is untracked (it must be committed by explicit path); there is no `.python-version`.

### Verified behaviour (this session)
- Tests: `uv run --extra dev pytest -q` -> `214 passed` (also with `-W default`: no warnings printed). Measured split at HEAD: 188 market + 3 database + 23 API (13 in test_api.py, 8 in test_chat.py, 2 in test_stream.py), from `pytest --collect-only`. Ruff: `All checks passed!`. `uv lock --check` -> `Resolved 48 packages` (lock is consistent with `pyproject.toml`).
- Health: `curl -i http://127.0.0.1:8765/api/health` -> `HTTP/1.1 200 OK`, body `{"status":"ok"}`.
- Startup log (verbatim): `INFO:app.market.factory:Market data source: GBM simulator`, `INFO:app.market.simulator:Simulator started with 10 tickers`. The log comes from `app/market/factory.py:41-47` (`logger.info("Market data source: GBM simulator")` and the Massive line `"Market data source: Massive API (poll every %.1fs)"`). The key itself is never logged by the factory.
- Python in use: `uv run python --version` -> `Python 3.13.0`. `uv python find 3.12` -> `No interpreter found for Python 3.12`; `uv python list 3.12` shows `cpython-3.12.14-windows-x86_64-none <download available>`.
- Default DB location: `db_path()` printed `C:\!Data\260720_CURSOR\projects\finally\db\finally.db`.
- Idempotence and UNIQUE: second `Database.init()` on the same file -> 10 watchlist rows; inserting a second `watchlist` row for `(default, AAPL)` raised `UNIQUE constraint failed: watchlist.user_id, watchlist.ticker`; a `positions` row inserted without `user_id` got `'default'`.
- Table columns (from `pragma table_info`): `users_profile ['id', 'cash_balance', 'created_at']`; all five other tables carry `user_id`.

## Gaps and fixes (what a plan should change)

1. **Spec conflict: `users_profile` has no `user_id`. RESOLVED by decision D1 (user-confirmed).** REQUIREMENTS DB-04 and ROADMAP success criterion 3 say every table has `user_id` defaulting to `"default"`. PLAN.md section 7 defines `users_profile` with `id TEXT PRIMARY KEY` and no `user_id`. The user chose the literal reading: `users_profile` gains `user_id TEXT NOT NULL DEFAULT 'default'` next to `id`, which stays the primary key. Plan 01-02 Task 3 makes this change, and its test `test_user_id_defaults_on_all_six_tables` checks all six tables. The earlier idea of treating `users_profile.id` as the user key is dropped.
2. **No tests for the success criteria that matter most.** Add: (a) all six tables exist; (b) row counts of all six tables identical across a second `init()` (and across a reopened file); (c) inserting a duplicate `(user_id, ticker)` into `watchlist` and `positions` raises `sqlite3.IntegrityError`; (d) `user_id` default via `PRAGMA table_info` (`dflt_value` is the string `'default'` with quotes); (e) startup log names the source via `caplog` for both sources (`MASSIVE_API_KEY` unset -> `GBM simulator` through the lifespan; set to a dummy -> `Massive` by calling `create_market_data_source` directly, never entering the lifespan, because starting the Massive source polls the network); (f) the lifespan sets `app.state.db` and the source is tracking the ten tickers (`client.app.state.source.get_tickers()`); (g) health returns exactly `{"status": "ok"}` with 200.
3. **`seed()` leaves a transaction open on failure** (`BEGIN`, two statements, `COMMIT` with no rollback path). Simplest fix: let `init()` use the same transaction helper the writes use, or wrap in `try/except: ROLLBACK; raise`.
4. **Lifespan has no `try/finally`.** If `source.start` raises, `db.close()` never runs. See Pattern 1. The current lifespan also reads `app.state.source` twice and starts a snapshot task that is Phase 2.
5. **Legacy sqlite transaction mode.** Switch to `autocommit=True` (Pattern 2); adopted in Plan 01-02 Task 3.
6. **Misleading docstring** in `routes/health.py` ("Liveness probe for Docker"); project uses Podman. Cosmetic.
7. **`anthropic` dependency** is Phase 6; remove it now.
8. **Python 3.12 not pinned.** FOUND-01 says Python 3.12 and the container will be 3.12, but the dev machine runs 3.13.0 and `requires-python = ">=3.12"` allows it. A `.python-version` file of `3.12` makes `uv run` pick 3.12 (uv downloads 3.12.14 once). See Q4.

## Common Pitfalls

### Pitfall 1: `main.py` pulls in out-of-scope code
**What goes wrong:** Phase 1 tests and `uv run` only pass because Phase 2-6 modules happen to be present; deleting them breaks `main.py`.
**How to avoid:** rewrite `main.py` first, then move the other code out, then re-run the full suite.
**Warning signs:** `ImportError: cannot import name 'portfolio' from 'app.routes'`.

### Pitfall 2: `TestClient` without `with` skips lifespan
**What goes wrong:** `app.state.db` missing, DB file never created, health still 200 (it does not touch the DB), so a test can pass while the DB path is untested.
**How to avoid:** always `with TestClient(create_app()) as c:` and assert the DB file exists in `tmp_path`.

### Pitfall 3: Developer `.env` leaking into tests
**What goes wrong:** `app.config` calls `load_dotenv(ROOT / ".env")` at import. If the local `.env` sets `MASSIVE_API_KEY`, `create_market_data_source` returns the Massive source and tests would try to hit the network. (I could not read `.env`: the secret-file guard blocked it, correctly. I only know the variable names from `.env.example`.) `load_dotenv` does not override variables already in the environment, so a fixture that removes the key after import is sufficient.
**How to avoid:** autouse fixture in `tests/conftest.py`: `monkeypatch.delenv("MASSIVE_API_KEY", raising=False)`. Tests that need it set it afterwards inside the test.

### Pitfall 4: Duplicate test module basenames
**What goes wrong:** `tests/api/test_stream.py` and `tests/market/test_stream.py` share a basename. It works today only because `tests/market/` has an `__init__.py` and `tests/api`/`tests/db` do not. Moving `test_stream.py` out in Phase 1 removes the clash; if it returns in Phase 4, add `__init__.py` to `tests/api` and `tests/db`.

### Pitfall 5: Relative `DB_PATH`
`DB_PATH` is resolved against the process working directory, not the repo. Fine locally (default is absolute from `ROOT`); document that container value `/app/db/finally.db` is absolute.

### Pitfall 6: Do not edit `app/market/`
`tests/market/` (all 8 modules) must keep passing unchanged; the lifespan only calls `create_market_data_source`, `start`, `stop`, `get_tickers`.

## Code Examples

### Constraint and default tests (sketch)
```python
import sqlite3
import pytest

TABLES = ["users_profile", "watchlist", "positions", "trades", "portfolio_snapshots", "chat_messages"]


def counts(db):
    return {t: db.query_one(f"SELECT COUNT(*) AS n FROM {t}")["n"] for t in TABLES}  # fixed names, no user input


def test_restart_keeps_every_row_count(tmp_path):
    first = Database(tmp_path / "t.db"); first.init(); before = counts(first); first.close()
    second = Database(tmp_path / "t.db"); second.init()
    assert counts(second) == before
    assert before["users_profile"] == 1 and before["watchlist"] == 10


def test_database_rejects_duplicate_watchlist_ticker(db):
    with pytest.raises(sqlite3.IntegrityError):
        db.conn.execute("INSERT INTO watchlist (id, ticker, added_at) VALUES ('x', 'AAPL', 't')")


def test_user_id_defaults_on_all_six_tables(db):
    for table in TABLES:
        cols = {r["name"]: r["dflt_value"] for r in db.query(f"PRAGMA table_info({table})")}
        assert cols["user_id"] == "'default'"
```
(The f-string table names are a fixed module constant; keep it that way. Production queries must stay parameterised.)

### Startup-log test (sketch)
```python
def test_startup_log_names_simulator(tmp_path, monkeypatch, caplog):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "t.db"))
    with caplog.at_level("INFO"), TestClient(create_app()):
        pass
    assert "GBM simulator" in caplog.text
```

## State of the Art

| Old Approach | Current Approach | Impact |
|--------------|------------------|--------|
| `@app.on_event("startup"/"shutdown")` | `lifespan=` async context manager [CITED: fastapi.tiangolo.com/advanced/events/] | Already used by the existing code |
| sqlite3 legacy `isolation_level` transaction control | `autocommit` attribute added in 3.12 (docs: "This is the recommended value of `autocommit`" refers to `False`; `True` = SQLite autocommit mode) [CITED: docs.python.org/3/library/sqlite3.html] | Optional polish only; the project uses explicit `BEGIN` so `autocommit=True` is the matching mode |
| Custom pytest event-loop fixtures | pytest-asyncio 1.x `asyncio_mode = "auto"` (already set) | The `event_loop_policy` fixture in `tests/conftest.py` is unnecessary. asyncio's policy system is deprecated from Python 3.14 [ASSUMED], so removing the fixture avoids a future warning |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Pinning `.python-version` to 3.12 is desired (uv downloads 3.12.14 on first run on this machine) | Gaps 8, structure | Needs network on first run; user may prefer to leave 3.13 and rely on `>=3.12` |
| A2 | asyncio policy classes are deprecated from Python 3.14 (reason to drop the `event_loop_policy` fixture) | State of the Art | None for correctness; the fixture is unneeded either way |
| A3 | Upgrading the lock to latest (fastapi 0.164, starlette 1.10 major) will keep all tests green | Open Question Q3 | Unknown regressions; not tested this session |
| A4 | The `massive` client does not log the API key in its own log lines (header-based auth) | Security Domain | Key leak in logs; confirm with a one-off log inspection when `MASSIVE_API_KEY` is set |
| A5 | `ruff` default rule set (`E,F,I,N,W`) is sufficient for TEST-01 | Validation | None |

## Open Questions (RESOLVED)

1. **What happens to the Phase 2-6 code from the earlier attempt? RESOLVED: move, do not delete.** Plan 01-01 Tasks 1 and 3 move `errors.py`, `services/{portfolio,pricing,snapshots,watchlist,chat,tickers}.py`, `routes/{portfolio,watchlist,chat}.py`, `llm/`, and `tests/api/{test_api,test_chat,test_stream}.py` into the gitignored `prior-impl/` folder at the repo root, with mirrored relative paths. The pre-trim originals of the four rewritten files are copied there too. Outside `backend/` (`frontend/`, `scripts/`, `Containerfile`, `test/`) nothing is touched in Phase 1.
2. **`users_profile.user_id` conflict. RESOLVED (user-confirmed, decision D1):** add `user_id TEXT NOT NULL DEFAULT 'default'` to `users_profile`, alongside `id` as the primary key. All six tables then satisfy DB-04 literally. Implemented in Plan 01-02 Task 3, tested by `test_user_id_defaults_on_all_six_tables`.
3. **Upgrade the lock to the latest releases? RESOLVED: out of scope for Phase 1.** No Phase 1 task runs `uv lock --upgrade`, `uv add` or `uv sync --upgrade`. The locked versions of fastapi, starlette, pytest, ruff and uvicorn must stay where they are, and Plan 01-02 Task 1 guards this. Any upgrade is a later, separately gated step.
4. **Pin Python 3.12 locally? RESOLVED: pin it.** Plan 01-02 Task 1 creates `backend/.python-version` with `3.12`, so `uv run` uses 3.12 and downloads it once if needed.
5. **What does "`uv run` starts the app" mean? RESOLVED: the documented command, no script entry.** The README documents `cd backend && uv run uvicorn app.main:app --port 8000` (Plan 01-03 Task 3). No `[project.scripts]` entry is added.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| uv | all | yes | 0.12.9 | - |
| Python 3.12 | FOUND-01 (container), optional local pin | no (3.13.0, 3.11.0 installed; 3.12.14 downloadable by uv) | - | `requires-python >=3.12` allows 3.13 |
| curl | manual health check | yes | - | TestClient |
| Network (PyPI) | only for an upgrade or 3.12 download | yes | - | - |
| Node, Podman | not needed in Phase 1 | - | - | - |

**Missing dependencies with no fallback:** none.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2 + pytest-asyncio 1.3.0 (`asyncio_mode = "auto"`), Starlette `TestClient` (httpx 0.28.1) |
| Config file | `backend/pyproject.toml` (`[tool.pytest.ini_options]`, `testpaths = ["tests"]`) |
| Quick run command | `cd backend && uv run --extra dev pytest tests/db tests/api -q` |
| Full suite command | `cd backend && uv run --extra dev pytest -q && uv run --extra dev ruff check app/ tests/` (about 10 s, measured) |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| FOUND-01 | Lock consistent, deps resolve | smoke | `uv lock --check` | n/a (command) |
| FOUND-02 | Health returns 200 `{"status": "ok"}` | integration | `uv run --extra dev pytest tests/api/test_health.py -q` | partly (test exists inside `tests/api/test_api.py`; extract) |
| FOUND-03 | `DB_PATH` env controls the file; file created in a missing parent dir | integration | `pytest tests/api/test_health.py::test_db_created_at_db_path` | Wave 0 |
| FOUND-04 | Lifespan creates the cache and source, starts the source tracking the ten tickers; log names the source | integration | `pytest tests/api/test_health.py::test_lifespan_creates_cache_and_source` and `::test_startup_log_names_simulator` | Wave 0 |
| DB-01 | Six tables exist after init | unit | `pytest tests/db/test_database.py::test_creates_all_tables` | Wave 0 |
| DB-02 | One profile at 10000.0, ten default tickers | unit | `pytest tests/db/test_database.py::test_seeds_profile_and_watchlist` | yes |
| DB-03 | Second init and a reopened file leave all six row counts unchanged | unit | `pytest tests/db/test_database.py::test_restart_keeps_every_row_count` | partly (`test_init_is_idempotent` covers watchlist only) |
| DB-04 | UNIQUE rejection on watchlist and positions; `user_id` defaults on all six tables; `DEFAULT_USER` used | unit | `pytest tests/db/test_database.py -k "duplicate or defaults"` | Wave 0 |
| DB-05 | `write()` serialises and rolls back | unit | `pytest tests/db/test_database.py::test_write_rolls_back_on_error` | yes (add a concurrent-writers test) |
| TEST-01 | Suite and lint green | full | the full-suite command above | yes |

### Sampling Rate
- **Per task commit:** the quick run command
- **Per wave merge / phase gate:** the full suite command, plus `uv lock --check`, plus a manual `uv run uvicorn app.main:app` and `curl /api/health` before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/api/test_health.py`: health, lifespan state, `DB_PATH`, startup log (extract from `test_api.py`)
- [ ] extend `tests/db/test_database.py`: tables exist, restart row counts, UNIQUE (watchlist and positions), concurrent-writer lock test (Plan 01-02 Task 2); `user_id` defaults on all six tables and a failed-seed rollback test (Plan 01-02 Task 3)
- [ ] `tests/conftest.py`: autouse `delenv("MASSIVE_API_KEY")`, drop the `event_loop_policy` fixture
- Framework install: none needed

## Security Domain

`security_enforcement` is true, ASVS level 1, block on high.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no (single-user, no login by design) | n/a |
| V3 Session Management | no | n/a |
| V4 Access Control | no in Phase 1; note the API is unauthenticated and must stay on localhost (local run binds uvicorn's default 127.0.0.1; container publishing is Phase 7) | document only |
| V5 Input Validation | limited: Phase 1 has no user-supplied input except env vars (`DB_PATH`, `MASSIVE_API_KEY`) | trusted config; ticker validation arrives in Phase 2 |
| V6 Cryptography | no | n/a |
| V7 Error Handling and Logging | yes | never log secrets; log only the source name |
| V14 Configuration | yes | `.env` gitignored (verified `.gitignore:138`); `.env.example` only is committed; no hardcoded keys |

### Known Threat Patterns

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| SQL injection via string-built SQL | Tampering | All existing queries use `?` parameters. The only interpolated SQL is table names from fixed constants (in test helpers, and in Phase 3's reset). Plan acceptance check: grep `app/` for f-strings containing `SELECT|INSERT|UPDATE|DELETE` and confirm none take external input |
| Secrets (`MASSIVE_API_KEY`, `ANTHROPIC_*`) in logs | Information disclosure | Factory logs only the source name and poll interval (`factory.py:41-47`). Do not log `os.environ`, the settings object or exceptions that embed headers. A4 (massive client's own logging) is unverified |
| `.env` committed | Information disclosure | Already ignored; do not stage it (stage by path). Note the secret-file guard blocked reading `.env` in this session, which is the intended protection |
| DB file path from env (`DB_PATH`) | Tampering | Trusted operator config, not request input; `Database` creates only the parent directory |
| Stray `NUL` file / `git add -A` | n/a | Stage explicit paths only |
| Unauthenticated API reachable beyond localhost | Spoofing / Elevation | Run uvicorn on default 127.0.0.1 locally; Phase 7 publishes the container port as `127.0.0.1:8000:8000` (per CONCERNS.md recommendation) |

No high-severity item remains open for Phase 1 provided the startup log shows only the source name.

## Project Constraints (from CLAUDE.md)

- `uv` only: `uv run`, `uv add`, `uv remove`; never `pip install` or `python3`.
- Simple, incremental, non-overengineered, no defensive programming; exception handling only where needed.
- Short modules and short functions; clear names; docstrings concise, few other comments.
- No emojis in code, print statements or logging.
- Use latest library APIs; identify and prove the root cause before fixing.
- Keep README concise.
- `backend/CLAUDE.md`: market data API usage (`create_market_data_source(cache)`, `start`, `stop`, `get_tickers`), tracked-set rule (`remove_ticker` only when on neither list), test commands `uv run --extra dev pytest -v` and `uv run --extra dev ruff check app/ tests/`.
- Project: `app/market/` must not change; do not touch `NUL`; do not use `git add -A`.
- Commit trailer (system reminder): end commit messages with `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.

## Sources

### Primary (HIGH confidence)
- Local files read and executed this session: `backend/pyproject.toml`, `app/main.py`, `app/config.py`, `app/db/database.py`, `app/db/schema.sql`, `app/routes/health.py`, `app/services/tracking.py`, `app/errors.py`, `app/market/factory.py`, `app/market/__init__.py`, `tests/conftest.py`, `tests/api/conftest.py`, `tests/db/test_database.py`; command output of pytest, ruff, `uv lock --check`, live uvicorn and a sqlite probe
- fastapi.tiangolo.com/advanced/events/ (lifespan recommended, `on_event` deprecated)
- docs.python.org/3/library/sqlite3.html (`autocommit` added in 3.12; `isolation_level` legacy)
- PyPI JSON API for latest versions of fastapi, uvicorn, pytest, pytest-asyncio, httpx, ruff, python-dotenv, starlette

### Secondary (MEDIUM confidence)
- `.planning/codebase/CONCERNS.md` (earlier mapping, cross-checked against the code above)

### Tertiary (LOW confidence)
- A2-A4 in the Assumptions Log

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, the stack is fixed by PLAN.md and verified by running it
- Architecture: HIGH, simple slice, verified live
- Pitfalls: MEDIUM-HIGH, from direct inspection; A2-A4 unverified

**Research date:** 2026-11-18
**Valid until:** 2026-12-18 (stable; library versions move quickly, re-check Q3 before upgrading)
