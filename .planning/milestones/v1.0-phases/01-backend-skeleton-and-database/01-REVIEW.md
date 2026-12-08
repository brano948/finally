---
phase: 01-backend-skeleton-and-database
reviewed: 2026-11-18T21:30:00Z
depth: standard
files_reviewed: 13
files_reviewed_list:
  - backend/.python-version
  - backend/README.md
  - backend/pyproject.toml
  - backend/app/main.py
  - backend/app/config.py
  - backend/app/db/database.py
  - backend/app/db/schema.sql
  - backend/app/routes/health.py
  - backend/app/services/tracking.py
  - backend/tests/conftest.py
  - backend/tests/api/conftest.py
  - backend/tests/api/test_health.py
  - backend/tests/db/test_database.py
findings:
  critical: 0
  warning: 2
  info: 7
  total: 9
  necessity: 0
status: issues_found
---

# Phase 1: Code Review Report

**Reviewed:** 2026-11-18T21:30:00Z
**Depth:** standard
**Files Reviewed:** 13
**Status:** issues_found

## Summary

Phase 1 is small and mostly sound. The 21 tests in `tests/api` and `tests/db` pass, and ruff is clean. The lifespan closes the database when `source.start()` fails. The seed runs in one transaction and rolls back on failure. The Massive key is never logged. The review found no security issues and no data-loss bugs in Phase 1 as it stands.

Two warnings concern `Database`, the write path every later phase will build on. `write()` can leave a transaction open if COMMIT fails. Reads on the shared connection can also see uncommitted writes. Both are cheap to fix now and expensive once Phase 2 trades depend on them. The rest are minor.

## Warnings

### WR-01: `write()` leaves the connection stuck in a transaction if COMMIT fails, and ROLLBACK can mask the real error

**File:** `backend/app/db/database.py:76-86`
**Issue:** `COMMIT` sits in the `else:` branch, outside the `try`. If COMMIT raises (for example disk full or an I/O error), no ROLLBACK runs, the lock is released and the transaction stays open. Every later `write()` then fails on `BEGIN` with "cannot start a transaction within a transaction", so all writes fail until restart.

The `except BaseException` branch has a related problem. Some SQLite errors roll the transaction back on their own. The unconditional `ROLLBACK` then raises "cannot rollback - no transaction is active". That error replaces the original exception, which hides the root cause.

The same pattern is in `seed()` (lines 54-58), but that runs once at startup, so the impact is small.
**Fix:**
```python
async with self._lock:
    self.conn.execute("BEGIN")
    try:
        yield self.conn
        self.conn.execute("COMMIT")
    except BaseException:
        if self.conn.in_transaction:
            self.conn.execute("ROLLBACK")
        raise
```

### WR-02: Reads on the shared connection see uncommitted data from an in-flight `write()` block

**File:** `backend/app/db/database.py:35,67-73,76-86`
**Issue:** There is one connection, and `query()` and `query_one()` do not take the lock. A `write()` block can `await` while its transaction is open. The test `test_concurrent_writers_serialise` does exactly this with `await asyncio.sleep(0)`. Phase 2 trades will do the same if they await market validation inside the block. Any `GET /api/portfolio`, `/api/watchlist` or the snapshot task that runs meanwhile reads the uncommitted state, because it uses the same connection. If the block then rolls back, the client has already seen cash or positions that never existed. Python threads add to this, since sync routes run in a threadpool on the same connection.
**Fix:** Do not await inside `write()` blocks. Document that rule on `write()` and have Phase 2 resolve prices and validate tickers before entering the block. Alternatively, give readers their own read-only connection, which sees only committed data once WAL is enabled. Add a test that starts a read while a write block is suspended.

## Info

### IN-01: Empty `DB_PATH` resolves to the current directory

**File:** `backend/app/config.py:18`
**Issue:** `os.environ.get("DB_PATH", default)` returns `""` when the variable is set but empty, for example `DB_PATH=` in a `--env-file`. `Path("")` is `.`, so `sqlite3.connect(".")` fails with an unhelpful "unable to open database file". `MASSIVE_API_KEY` already treats empty as unset.
**Fix:** `return Path(os.environ.get("DB_PATH") or ROOT / "db" / "finally.db")`

### IN-02: Connection leaks if `db.init()` raises

**File:** `backend/app/main.py:22-30`
**Issue:** `db.init()` is called before the `try`, so a failed init does not close the connection. The process is about to exit anyway, so the impact is minor. The same applies to `Database.__init__` between `connect` and the end of the constructor.
**Fix:** Move `db.init()` inside the `try`, or accept it as is. Phase 1 introduces no real harm here.

### IN-03: `basicConfig` runs at import time of `app.main`

**File:** `backend/app/main.py:14`
**Issue:** Importing the module configures the root logger as a side effect. It affects test collection, and `caplog` behaviour depends on it. Uvicorn's own logging config is unaffected.
**Fix:** Move it into `create_app()` or a `__main__`/startup hook.

### IN-04: Schema allows states the domain forbids

**File:** `backend/app/db/schema.sql:4,18,27`
**Issue:** There are no CHECK constraints. Nothing stops `cash_balance < 0`, `quantity <= 0`, `side` outside `buy`/`sell`, or `role` outside `user`/`assistant`. The plan rules out short selling and negative quantity at the service layer. Constraints at the database level would be a cheap backstop for the "no short selling" rule.
**Fix:** Add `CHECK (cash_balance >= 0)`, `CHECK (quantity > 0)`, `CHECK (side IN ('buy','sell'))` and `CHECK (role IN ('user','assistant'))`. Add them before real data exists, because `CREATE TABLE IF NOT EXISTS` will not alter existing tables.

### IN-05: `users_profile` has both `id` and `user_id`

**File:** `backend/app/db/schema.sql:2-3`, `backend/app/db/database.py:50`
**Issue:** The plan defines `users_profile` with `id`, `cash_balance` and `created_at`. The schema adds a `user_id` column that `seed()` never sets, and all queries use `id`. The column always holds the default, which is two sources of truth for the user key.
**Fix:** Drop `user_id` from `users_profile`, or key the table on it and remove `id`.

### IN-06: Tests of low value or brittle by design

**File:** `backend/tests/api/test_health.py:53-56, 99-104`
**Issue:** `test_exactly_one_api_route` asserts that no other route exists, so it will fail the moment Phase 2 adds a route. It needs to be deleted or rewritten then. `test_concurrent_health_requests` exercises a stateless handler through one shared `TestClient` and proves nothing about concurrency. `test_init_is_idempotent` counts watchlist rows but does not check that cash is untouched.
**Fix:** Delete or narrow the first two (for example, assert that `/api/health` is present). Add a cash assertion to the idempotence test.

### IN-07: Minor documentation and hygiene items

**File:** `backend/README.md:9`, `backend/app/db/database.py:12`
**Issue:**
- The README says `config.py` has "Settings read from .env (DB_PATH, DEFAULT_USER, DEFAULT_TICKERS, STARTING_CASH)". Only `DB_PATH` is read from the environment. The other three are hardcoded constants.
- `read_text()` takes no encoding, so it uses the locale encoding on Windows. The schema is ASCII today, so nothing breaks.
- An untracked file named `NUL` sits at the repository root, an artifact of a Windows `> NUL` redirect. It should be deleted and not committed.

**Fix:** Correct the README line. Use `read_text(encoding="utf-8")`. Delete `C:/!Data/260720_CURSOR/projects/finally/NUL`, for example with `rm -f ./NUL` in Git Bash.

---

_Reviewed: 2026-11-18T21:30:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
