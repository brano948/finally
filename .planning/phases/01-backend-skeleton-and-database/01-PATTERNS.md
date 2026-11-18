# Phase 1: Backend Skeleton and Database - Pattern Map

**Mapped:** 2026-11-18
**Files analyzed:** 14 (all under `backend/`)
**Analogs found:** 14 / 14 (all tracked-or-keep-list; see note)

Note on the tracked-source gate: the Phase 1 keep-list files (`app/config.py`, `app/db/*`, `app/routes/health.py`, `app/services/tracking.py`, `app/main.py`, `tests/api/conftest.py`, `tests/db/test_database.py`) are untracked working-tree code, not gitignored mirrors. They are the intended self-analogs (edit in place). The only tracked analogs are in `app/market/` and `tests/market/` (confirmed by `git ls-files`). All paths are relative to `C:/!Data/260720_CURSOR/projects/finally/backend/`.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|
| `app/main.py` (rewrite) | app factory / lifespan | request-response + lifecycle | itself (current, lines 22-34, 42-53) | exact (trim) |
| `app/config.py` (trim) | config | transform | itself (lines 1-18) | exact (trim) |
| `app/db/database.py` (harden) | service/model | CRUD, file-I/O | itself | exact (edit) |
| `app/db/schema.sql` (edit) | migration/schema | CRUD | itself | exact (edit) |
| `app/db/__init__.py` | package export | n/a | itself | exact (keep) |
| `app/routes/health.py` | route | request-response | itself | exact (docstring only) |
| `app/services/tracking.py` (trim) | service | CRUD (read) | itself (lines 8-15) | exact (drop `sync_tracked`) |
| `tests/conftest.py` (replace) | test config | n/a | `tests/api/conftest.py` line 13 | role-match |
| `tests/api/conftest.py` | test fixture | request-response | itself | exact (drop `STATIC_DIR`) |
| `tests/api/test_health.py` (new) | test | request-response | `tests/api/test_api.py::test_health` + `tests/api/conftest.py` | role-match |
| `tests/db/test_database.py` (extend) | test | CRUD | itself | exact |
| `pyproject.toml` / `uv.lock` | config | n/a | working-tree diff | n/a (`uv remove anthropic`) |
| `.python-version` (new, optional) | config | n/a | none | no analog |
| `app/market/*` | UNCHANGED | - | - | do not edit |

## Pattern Assignments

### `app/main.py` (rewrite: health + lifespan only)

**Analog:** current `app/main.py` lines 3-34, 42-53; market factory `app/market/factory.py:32-47`.

**Imports to keep** (trim everything else: `asyncio`, `HTTPException`, `RequestValidationError`, `FileResponse`, `JSONResponse`, `static_dir`, `errors`, `create_stream_router`, `snapshots`, `portfolio/watchlist/chat`):
```python
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import db_path
from app.db import Database
from app.market import PriceCache, create_market_data_source
from app.routes import health
from app.services.tracking import wanted_tickers

logging.basicConfig(level=logging.INFO)
```

**Lifespan** (decision D2: the lifespan creates the cache and the source, per FOUND-04; try/finally per RESEARCH Pattern 1):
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

**App factory** (trimmed; creates no cache and no source, the lifespan owns both):
```python
def create_app() -> FastAPI:
    app = FastAPI(title="FinAlly", lifespan=lifespan)
    app.include_router(health.router)
    return app


app = create_app()
```
Phase 2 will re-add the snapshot task cancel inside the `finally` before `source.stop()`.

---

### `app/config.py` (trim)

**Analog:** itself, lines 1-18. Keep `ROOT`, `load_dotenv(ROOT / ".env")`, `DEFAULT_USER`, `DEFAULT_TICKERS`, `STARTING_CASH`, `db_path()`. Delete `static_dir()` (lines 21-23) and `llm_mock()` (lines 26-28).
```python
ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

def db_path() -> Path:
    """SQLite file location: DB_PATH env var, else <root>/db/finally.db."""
    return Path(os.environ.get("DB_PATH", ROOT / "db" / "finally.db"))
```

---

### `app/db/database.py` and `app/db/schema.sql` (harden)

**Analog:** itself. Edits per RESEARCH "Gaps and fixes":

1. Connection (line 35) -> non-legacy mode, same manual BEGIN semantics:
```python
self.conn = sqlite3.connect(path, check_same_thread=False, autocommit=True)
```
2. `seed()` (lines 45-53) leaves a transaction open on error. Mirror the rollback structure of `write()` (lines 70-81):
```python
self.conn.execute("BEGIN")
try:
    ...inserts...
except BaseException:
    self.conn.execute("ROLLBACK")
    raise
self.conn.execute("COMMIT")
```
3. Idempotence guard to keep (lines 39-43): `init()` runs `executescript(SCHEMA)` then seeds only if `SELECT 1 FROM users_profile WHERE id = ?` is empty.
4. Write lock pattern to keep unchanged (DB-05, lines 70-81): `asyncio.Lock` + `BEGIN` / `yield` / `ROLLBACK` on `BaseException` / `COMMIT`.
5. Parameterised queries only (`?` placeholders), as in `query` / `query_one` (lines 62-68).

**schema.sql**: `users_profile` (lines 1-5) gets a `user_id` column alongside `id` (decision D1, user-confirmed; RESEARCH Open Questions Q2). `id` stays the primary key with no default change. Copy the pattern the other five tables already use:
```sql
user_id TEXT NOT NULL DEFAULT 'default',
...
UNIQUE (user_id, ticker)   -- watchlist (line 11) and positions (line 20)
```
All DDL stays `CREATE TABLE IF NOT EXISTS`.

---

### `app/routes/health.py`

**Analog:** itself (lines 1-11). Only change: docstring "Liveness probe for Docker" -> "Liveness probe for Podman/deployment".
```python
router = APIRouter(prefix="/api")

@router.get("/health")
async def health() -> dict:
    return {"status": "ok"}
```
Routing convention for later phases: one `router = APIRouter(prefix="/api")` per module, included in `create_app()`.

---

### `app/services/tracking.py` (trim)

**Analog:** itself lines 8-15. Keep only `wanted_tickers`; delete `sync_tracked` (lines 18-25) and the now-unused `MarketDataSource` import (line 5).
```python
def wanted_tickers(db: Database) -> set[str]:
    rows = db.query(
        "SELECT ticker FROM watchlist WHERE user_id = ? "
        "UNION SELECT ticker FROM positions WHERE user_id = ?",
        (DEFAULT_USER, DEFAULT_USER),
    )
    return {r["ticker"] for r in rows}
```

---

### `tests/conftest.py` (replace)

**Analog:** `tests/api/conftest.py` line 13 (`monkeypatch.delenv("MASSIVE_API_KEY", raising=False)`). Replace the `event_loop_policy` fixture with:
```python
@pytest.fixture(autouse=True)
def no_massive_key(monkeypatch):
    """Never let a developer .env select the Massive source in tests."""
    monkeypatch.delenv("MASSIVE_API_KEY", raising=False)
```
Note: `tests/market/` tests must still pass; they create their own sources.

### `tests/api/conftest.py` (keep, trim)

**Analog:** itself, lines 9-15. Drop the `STATIC_DIR` setenv (line 12; `static_dir` is removed). Use `with TestClient(create_app()) as c:` so lifespan runs (Pitfall 2).
```python
@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    with TestClient(create_app()) as c:
        yield c
```

### `tests/api/test_health.py` (new)

**Analog:** `tests/api/test_api.py` line 4-5 (`test_health`) for the assertion; RESEARCH "Startup-log test" for the caplog test.
```python
def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_lifespan_creates_db_and_tracks_tickers(client, tmp_path):
    assert (tmp_path / "test.db").exists()
    assert len(client.app.state.source.get_tickers()) == 10

def test_lifespan_creates_cache_and_source(client):
    assert isinstance(client.app.state.cache, PriceCache)
    assert len(client.app.state.cache) == 10

def test_startup_log_names_simulator(tmp_path, monkeypatch, caplog):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "t.db"))
    with caplog.at_level("INFO"), TestClient(create_app()):
        pass
    assert "GBM simulator" in caplog.text
```
Massive-log variant (decision D2): set `MASSIVE_API_KEY` to a dummy, call `create_market_data_source(PriceCache())` directly and assert the log text contains "Massive API" and does not contain the dummy key. Do not enter the lifespan with the dummy key, because the Massive source polls the network on start.

Failed-start variant: monkeypatch `app.main.create_market_data_source` to return a fake source whose `start` raises, then enter `TestClient` and assert the error re-raises and `app.state.db` is closed (the lifespan builds the source, so the patch must target the name `app.main` imports).

### `tests/db/test_database.py` (extend)

**Analog:** itself. Reuse the `db` fixture (lines 8-13) and the async test style (line 29, `asyncio_mode = "auto"`, no decorator). Add the tests from RESEARCH "Code Examples": `test_creates_all_tables`, `test_restart_keeps_every_row_count` (reopen same file), `test_database_rejects_duplicate_watchlist_ticker` and positions equivalent (`pytest.raises(sqlite3.IntegrityError)`), `test_user_id_defaults_on_all_six_tables` (`PRAGMA table_info` over all six tables, `dflt_value == "'default'"`, `notnull == 1`), plus a concurrent-writers test using `asyncio.gather` over `db.write()` and a failed-seed rollback test.

## Shared Patterns

### Market source contract (do not modify)
**Source:** `app/market/factory.py:32-47`; `app/market/__init__.py` exports `PriceCache`, `create_market_data_source`, `MarketDataSource`.
**Apply to:** `main.py` only. Use only `create_market_data_source(cache)`, `await source.start(tickers)`, `await source.stop()`, `source.get_tickers()`. The factory is the only reader of `MASSIVE_API_KEY` and logs only the source name (never the key).

### Logging
**Source:** `app/main.py:19` `logging.basicConfig(level=logging.INFO)`; module loggers via `logger = logging.getLogger(__name__)` (factory.py:13). No emojis.

### Parameterised SQL
**Source:** `app/db/database.py:62-68`, `app/services/tracking.py:10-14`. Never string-build SQL from external input; f-string table names allowed only from fixed test constants.

### Test the real app with lifespan
**Source:** `tests/api/conftest.py:9-15`. Always `with TestClient(create_app())`, tmp `DB_PATH`.

## No Analog Found

| File | Role | Data Flow | Reason |
|---|---|---|---|
| `.python-version` | config | n/a | New pin (`3.12`); no analog (optional, RESEARCH A1/Q4) |
| Move-out of Phase 2-6 code to `prior-impl/` | housekeeping | n/a | Not a code pattern; see RESEARCH Q1. Leave `app/market/`, `tests/market/` untouched |

## Out of scope (must leave `app/` and `tests/` before Phase 1 closes)
`app/errors.py`, `app/llm/`, `app/services/{portfolio,pricing,snapshots,watchlist,chat,tickers}.py`, `app/routes/{portfolio,watchlist,chat}.py`, `tests/api/{test_api,test_chat,test_stream}.py`. Rewrite `main.py` first, then move, then re-run `uv run --extra dev pytest -q` and `ruff check app/ tests/`.

## Metadata

**Analog search scope:** `backend/app/`, `backend/tests/`, `app/market/factory.py`
**Files scanned:** 12 read in full
**Pattern extraction date:** 2026-11-18
