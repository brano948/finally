# Phase 2: Portfolio, Trading and Snapshots - Pattern Map

**Mapped:** 2026-11-18
**Files analyzed:** 13 (9 new, 4 modified)
**Analogs found:** 11 / 13 (2 files have no in-repo analog; see No Analog Found)

## Source Scope Note

Every analog below is git-tracked (`git ls-files` verified). `prior-impl/` is gitignored (`.gitignore:217`) and is NOT an analog path. It is listed only as a port source for code already quoted in 02-RESEARCH.md (`services/portfolio.py`, `snapshots.py`, `tickers.py`, `pricing.py`, `errors.py`, `routes/portfolio.py`). Do not cite `prior-impl/` paths in plans; copy the excerpts from 02-RESEARCH.md instead.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|
| `backend/app/errors.py` (new) | utility | request-response | `backend/app/routes/health.py` (module style) + 02-RESEARCH.md Pattern 2 | partial |
| `backend/app/main.py` (modified) | config (app factory / lifespan) | event-driven | `backend/app/main.py` itself | exact |
| `backend/app/routes/portfolio.py` (new) | controller (router) | request-response | `backend/app/routes/health.py` | exact |
| `backend/app/services/tickers.py` (new) | utility | transform | `backend/app/services/tracking.py` | role-match |
| `backend/app/services/pricing.py` (new) | service | request-response | `backend/app/market/interface.py` (consumer contract) | partial |
| `backend/app/services/tracking.py` (modified: add `sync_tracked`) | service | CRUD | `backend/app/services/tracking.py` | exact |
| `backend/app/services/portfolio.py` (new) | service | CRUD | `backend/app/db/database.py` (write/query) + `backend/app/services/tracking.py` | role-match |
| `backend/app/services/snapshots.py` (new) | service | batch (periodic) | `backend/app/market/simulator.py` (in-process background task) | role-match |
| `backend/app/db/database.py` (read-only use; no change expected) | model/storage | CRUD | itself | exact |
| `backend/tests/services/test_portfolio.py` (new) | test | CRUD | `backend/tests/db/test_database.py` | role-match |
| `backend/tests/services/test_tickers.py` (new) | test | transform | `backend/tests/market/test_models.py` | role-match |
| `backend/tests/services/test_snapshots.py` (new) | test | batch | `backend/tests/market/test_simulator_source.py` | role-match |
| `backend/tests/api/test_portfolio_api.py` (new) | test | request-response | `backend/tests/api/test_health.py` | exact |
| `backend/tests/api/test_errors.py` (new) | test | request-response | `backend/tests/api/test_health.py` | exact |
| `backend/tests/api/test_health.py` (modified: fix `test_exactly_one_api_route`) | test | request-response | itself | exact |
| `backend/tests/api/conftest.py` (modified: add `FrozenSource` seam or new conftest) | test fixture | request-response | itself | exact |

Note: 14 rows above; `database.py` is read-only and listed for reference. `tests/services/` and `tests/api/` have no `__init__.py`, so test basenames must be unique across these folders (02-RESEARCH.md Pitfall, probe-verified).

## Pattern Assignments

### `backend/app/main.py` (config, event-driven) - MODIFIED

**Analog:** `backend/app/main.py` (current lifespan, lines 17-30; factory lines 33-37)

**Imports pattern** (lines 3-12):
```python
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import db_path
from app.db import Database
from app.market import PriceCache, create_market_data_source
from app.routes import health
from app.services.tracking import wanted_tickers
```
Add: `asyncio`, `from app.routes import health, portfolio`, `from app.errors import register_handlers` (or equivalent), `from app.services import snapshots`.

**Lifespan pattern** (lines 17-30, current; FOUND-05 target shape from 02-RESEARCH.md Pattern 1):
```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create the cache and market source, open the database; always release both."""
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
Required change: move `db.init()` inside `try`; create the snapshot task after `source.start`; in `finally` cancel and await the task BEFORE `source.stop()` and `db.close()`. Read the interval at call time: `snapshots.INTERVAL_SECONDS`, not as a default argument.

**Factory pattern** (lines 33-37):
```python
def create_app() -> FastAPI:
    """Build the application and mount the health router."""
    app = FastAPI(title="FinAlly", lifespan=lifespan)
    app.include_router(health.router)
    return app
```
Register exception handlers here (before the app serves), and include `portfolio.router`. Do not register handlers after a TestClient exists (02-RESEARCH.md Pattern 2).

---

### `backend/app/routes/portfolio.py` (controller, request-response) - NEW

**Analog:** `backend/app/routes/health.py`

**Router pattern** (full file, lines 1-11):
```python
"""Health check."""

from fastapi import APIRouter

router = APIRouter(prefix="/api")


@router.get("/health")
async def health() -> dict:
    """Liveness probe for Podman/deployment."""
    return {"status": "ok"}
```
Copy: `router = APIRouter(prefix="/api")`, docstring on each handler, async handlers, plain dict return.

**Core pattern to add** (from 02-RESEARCH.md Pattern 2 / route model; `TradeRequest` is a pydantic model, FastAPI adds the 422 -> 400 mapping through the RequestValidationError handler):
```python
from pydantic import BaseModel
from fastapi import Request

class TradeRequest(BaseModel):
    ticker: str
    quantity: float
    side: str

@router.post("/portfolio/trade")
async def trade(body: TradeRequest, request: Request) -> dict:
    """Execute a market order at the cache price. Shared service with chat."""
    return await execute_trade(request.app.state.db, request.app.state.cache,
                               request.app.state.source, body.ticker, body.quantity, body.side)

@router.get("/portfolio")
async def portfolio(request: Request) -> dict:
    """Cash, positions and total value at current cache prices."""
    return get_portfolio(request.app.state.db, request.app.state.cache)

@router.get("/portfolio/history")
async def history(request: Request) -> list[dict]:
    """Portfolio value snapshots from the last 24 hours, oldest first."""
    return get_history(request.app.state.db)
```
Route must reference `app.services.portfolio.execute_trade` (TRADE-10: REST and chat share it). Do not add reset here (Phase 3).

---

### `backend/app/services/tracking.py` (service, CRUD) - MODIFIED (add `sync_tracked`)

**Analog:** `backend/app/services/tracking.py` (full file, lines 1-14)

**Existing pattern** (lines 1-14):
```python
"""Query for the union of watchlist and open-position tickers."""

from app.config import DEFAULT_USER
from app.db import Database


def wanted_tickers(db: Database) -> set[str]:
    """Tickers on the watchlist or held as a position."""
    rows = db.query(
        "SELECT ticker FROM watchlist WHERE user_id = ? "
        "UNION SELECT ticker FROM positions WHERE user_id = ?",
        (DEFAULT_USER, DEFAULT_USER),
    )
    return {r["ticker"] for r in rows}
```
Add `sync_tracked(db, source)` following the same docstring and query style: compute `wanted_tickers(db)` against `set(source.get_tickers())`, call `source.add_ticker` for wanted-not-tracked and `source.remove_ticker` for tracked-not-wanted. Source: `backend/app/market/interface.py` (`get_tickers`, `add_ticker`, `remove_ticker`, documented at lines 50-53). Per `backend/CLAUDE.md`, `remove_ticker` is allowed only when a ticker is on neither list, which this diff guarantees.

---

### `backend/app/services/pricing.py` (service, request-response) - NEW

**Analog (consumer contract):** `backend/app/market/interface.py` (`validate_ticker` contract, lines ~40-53) and `backend/app/market/massive_client.py:155-159` (`NOT_FOUND` -> False).

**Pattern to follow** (from 02-RESEARCH.md `ensure_price`):
```python
import logging
from massive.exceptions import BadResponse
from urllib3.exceptions import HTTPError
from app.errors import AppError

logger = logging.getLogger(__name__)

async def ensure_price(ticker, cache, source) -> None:
    """Make sure the ticker has a cached price; validate unseen tickers with the source."""
    if ticker in cache:
        return
    try:
        known = await source.validate_ticker(ticker)
    except (BadResponse, HTTPError) as exc:
        logger.warning("market data failure for %s: %s", ticker, exc)
        raise AppError("market_unavailable", "market data provider unavailable") from exc
    if not known:
        raise AppError("unknown_ticker", f"no market data for {ticker}")
```
Logging: module-level `logging.getLogger(__name__)` matches the `logging` usage in `main.py`. No upstream body is echoed.

---

### `backend/app/services/tickers.py` (utility, transform) - NEW

**Analog:** `backend/app/services/tracking.py` (module docstring + small typed function style). Constants style from `backend/app/config.py` (uppercase module constants).

**Pattern** (from 02-RESEARCH.md normalisation, hardened for Pitfalls 4 and 5):
```python
"""Ticker and quantity normalisation at the API boundary."""

import math
import re

from app.errors import AppError

TICKER_RE = re.compile(r"[A-Za-z.\-]{1,5}")

def normalize_ticker(raw: str) -> str:
    """Trim, validate ASCII letters/.- then uppercase."""
    stripped = (raw or "").strip()
    if not TICKER_RE.fullmatch(stripped):
        raise AppError("invalid_ticker", f"'{raw}' is not a valid ticker")
    return stripped.upper()

def normalize_quantity(raw: float) -> float:
    """Round to 4 dp; reject non-finite values and values <= 0."""
    try:
        quantity = round(float(raw), 4)
    except (TypeError, ValueError):
        raise AppError("invalid_quantity", f"'{raw}' is not a number") from None
    if not math.isfinite(quantity) or quantity <= 0:
        raise AppError("invalid_quantity", "quantity must be a finite number greater than 0")
    return quantity
```
Order matters: ASCII regex before `upper()` (Pitfall 5); `isfinite` after rounding (Pitfall 4).

---

### `backend/app/errors.py` (utility, request-response) - NEW

**Analog:** no in-repo error module exists yet. Style analog: `backend/app/routes/health.py` (docstring-first module). Handler shape from 02-RESEARCH.md Pattern 2.

**Pattern:**
```python
"""Error contract: every error body is {"error": code, "detail": text}."""

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

STATUS = {
    "invalid_ticker": 400, "invalid_quantity": 400, "invalid_request": 400,
    "insufficient_cash": 400, "insufficient_shares": 400,
    "duplicate_watchlist": 400, "not_in_watchlist": 400,
    "unknown_ticker": 404, "market_unavailable": 502, "chat_unavailable": 503,
}

class AppError(Exception):
    """Contract error with a code from STATUS and a readable detail."""
    def __init__(self, code: str, detail: str):
        super().__init__(detail)
        self.code, self.detail = code, detail

async def app_error_handler(request, exc: AppError) -> JSONResponse:
    return JSONResponse({"error": exc.code, "detail": exc.detail}, STATUS[exc.code])

async def validation_handler(request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse({"error": "invalid_request", "detail": str(exc.errors())}, 400)

async def http_error_handler(request, exc: StarletteHTTPException) -> JSONResponse:
    code = {404: "not_found", 405: "method_not_allowed"}.get(exc.status_code, "http_error")
    return JSONResponse({"error": code, "detail": exc.detail}, exc.status_code)

def register_handlers(app: FastAPI) -> None:
    """Attach the three handlers; call from create_app()."""
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(RequestValidationError, validation_handler)
    app.add_exception_handler(StarletteHTTPException, http_error_handler)
```
Discretion: 404/405 code names are additive (A4).

---

### `backend/app/services/portfolio.py` (service, CRUD) - NEW

**Analog:** `backend/app/db/database.py` (`write()` and `query()` usage; lines 80-98) and `backend/app/services/tracking.py` (query style). Transaction rule from `Database.write()` docstring (lines 89-90).

**Write-block pattern** (copy from 02-RESEARCH.md Pattern 3, grounded in `database.py:88-98`):
```python
async def execute_trade(db, cache, source, ticker, quantity, side) -> dict:
    """Fill a market order at the cache price. Shared by the REST route and the LLM."""
    ticker = normalize_ticker(ticker)
    quantity = normalize_quantity(quantity)
    if side not in SIDES:
        raise AppError("invalid_request", f"side must be 'buy' or 'sell', got '{side}'")
    await ensure_price(ticker, cache, source)
    try:
        async with db.write() as conn:
            price = cache.get_price(ticker)
            if price is None:
                raise AppError("market_unavailable", f"no price for {ticker}, retry")
            (apply_buy if side == "buy" else apply_sell)(conn, ticker, quantity, price)
            trade = insert_trade(conn, ticker, side, quantity, price)
    finally:
        await sync_tracked(db, source)
    await record_snapshot(db, cache)
    return trade
```
Rule: inside `write()`, every read goes through `conn.execute(...)` (never `db.query`). No `await` inside the block.

**Read pattern outside a write block** (`database.py:80-86` `query` / `query_one`):
```python
rows = db.query("SELECT ticker, quantity, avg_cost FROM positions WHERE user_id = ? ORDER BY ticker", (DEFAULT_USER,))
cash = db.query_one("SELECT cash_balance FROM users_profile WHERE id = ?", (DEFAULT_USER,))[0]
```

**Buy/sell logic** (from 02-RESEARCH.md; cash read on `conn`, avg_cost weighted on buy and untouched on sell, full sell deletes row):
```python
def apply_sell(conn, ticker, quantity, price) -> None:
    pos = find_position(conn, ticker)
    held = pos["quantity"] if pos else 0.0
    if quantity > held:
        raise AppError("insufficient_shares", f"cannot sell {quantity} {ticker}, you hold {held}")
    conn.execute("UPDATE users_profile SET cash_balance = cash_balance + ? WHERE id = ?",
                 (quantity * price, DEFAULT_USER))
    remaining = round(held - quantity, 4)
    if remaining == 0:
        conn.execute("DELETE FROM positions WHERE id = ?", (pos["id"],))
    else:
        conn.execute("UPDATE positions SET quantity = ?, updated_at = ? WHERE id = ?",
                     (remaining, now(), pos["id"]))
```
Use `now()` and `new_id()` from `app.db.database` (lines 15-22). Use `EPSILON = 1e-6` for the cash comparison only.

**Valuation** (`get_portfolio`, `value_position`, `get_history`) and the snapshot writer: see 02-RESEARCH.md "Portfolio valuation" and "History and snapshots". `get_history` uses `datetime.now(UTC) - timedelta(hours=24)` isoformat, matching `now()` format from `database.py:17`.

**Snapshot write** (`record_snapshot`): `async with db.write() as conn:` then `valuation via conn`, `INSERT INTO portfolio_snapshots (id, user_id, total_value, recorded_at)`. Schema: `backend/app/db/schema.sql` (tables `positions`, `trades`, `portfolio_snapshots` columns per PLAN.md section 7).

---

### `backend/app/services/snapshots.py` (service, batch) - NEW

**Analog:** `backend/app/market/simulator.py` (in-process background task driven by asyncio, started and stopped by the source) and `backend/app/market/stream.py` for loop style. Confirm exact loop shape by reading these two files before writing.

**Pattern** (from 02-RESEARCH.md; Pitfall 8 applied):
```python
"""Periodic portfolio snapshots for the P&L chart."""

import asyncio
import logging

from app.services.portfolio import record_snapshot

logger = logging.getLogger(__name__)

INTERVAL_SECONDS = 30.0

async def snapshot_loop(db, cache, interval: float) -> None:
    """Record a snapshot now, then every interval seconds. Failures are logged, not fatal."""
    while True:
        try:
            await record_snapshot(db, cache)
        except Exception:
            logger.exception("snapshot failed")
        await asyncio.sleep(interval)
```
Caller in lifespan passes `snapshots.INTERVAL_SECONDS` at call time (never a default argument).

---

### `backend/tests/services/test_portfolio.py` (test, CRUD) - NEW

**Analog:** `backend/tests/db/test_database.py` (fixture and helper style, lines 1-40)

**Fixture pattern** (lines 21-26):
```python
@pytest.fixture
def db(tmp_path):
    database = Database(tmp_path / "t.db")
    database.init()
    yield database
    database.close()
```
Copy this fixture. Use a bare `PriceCache()` with `cache.update("AAPL", price)` for deterministic math (no moving simulator). Helper `counts(database)` (lines 37-39) is reusable for "nothing changed" rejection tests.

**Async write in tests** (`test_health.py:84-86`):
```python
async def _clear_watchlist(db):
    async with db.write() as conn:
        conn.execute("DELETE FROM watchlist")
```
Use `asyncio.run(...)` in sync tests or `async def` tests (pytest-asyncio `asyncio_mode = "auto"`).

**Hand-calculated fixture** (02-RESEARCH.md Validation Architecture): buy 10 AAPL @100 -> cash 9000; price 120 buy 10 -> cash 7800, qty 20, avg 110.0; price 90 sell 5 -> cash 8250, qty 15, avg 110; unrealized -300.0; pct_change -0.181818; total 9600.0. Use `pytest.approx`.

---

### `backend/tests/services/test_tickers.py` (test, transform) - NEW

**Analog:** `backend/tests/market/test_models.py` (plain pytest functions asserting pure transforms). Read it for naming style before writing.

Cases: `" aapl "` -> `AAPL`; `AB1`, `TOOLONG`, `ß`, `""` -> `invalid_ticker`; `0`, `-1`, `nan`, `inf`, `0.00001` -> `invalid_quantity`; `1.23456` -> `1.2346`.

---

### `backend/tests/services/test_snapshots.py` (test, batch) - NEW

**Analog:** `backend/tests/market/test_simulator_source.py` (async source tests). Read it before writing.

Cases: `snapshot_loop(db, cache, interval=0.01)` writes several rows; a failure inside `record_snapshot` (monkeypatched to raise) does not stop the loop; cancellation exits cleanly.

---

### `backend/tests/api/test_portfolio_api.py` and `test_errors.py` (test, request-response) - NEW

**Analog:** `backend/tests/api/test_health.py` (lines 17-20, TestClient style) and `backend/tests/api/conftest.py` (lines 9-13, `client` fixture).

**Client fixture pattern** (`tests/api/conftest.py`, full file):
```python
@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    with TestClient(create_app()) as c:
        yield c
```
**Request pattern** (`test_health.py:17-20`):
```python
def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```
**Failed-start pattern** (`test_health.py:68-81`): patch `app.main.create_market_data_source` with `AsyncMock` whose `start` raises; use the same seam for the FOUND-05 shutdown test.

**Frozen source** (to add in `tests/api/conftest.py`): the `FrozenSource` class from 02-RESEARCH.md "Frozen source for deterministic API tests", injected via `monkeypatch.setattr("app.main.create_market_data_source", lambda cache: FrozenSource(cache, {"AAPL": 100.0}))`.

Pitfall: a startup snapshot adds one history row, so assert deltas (`>= 1`), never absolute counts.

---

### `backend/tests/api/test_health.py` (test) - MODIFIED

**Analog:** itself. Lines 53-56 `test_exactly_one_api_route` asserts `paths == ["/api/health"]` and will fail once the portfolio router is included. Rewrite to assert `"/api/health" in paths` (or delete it) per 02-RESEARCH.md Wave 0 gap.

---

## Shared Patterns

### Database access and transactions
**Source:** `backend/app/db/database.py:80-98`
**Apply to:** `services/portfolio.py`, `services/snapshots.py`, `services/tracking.py`
```python
def query(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
    return self.reader.execute(sql, params).fetchall()

@asynccontextmanager
async def write(self):
    async with self._lock:
        self.conn.execute("BEGIN")
        try:
            yield self.conn
            self.conn.execute("COMMIT")
        except BaseException:
            self.rollback()
            raise
```
Rule: reads outside `write()` use `db.query` / `db.query_one`; reads inside `write()` use `conn.execute`. No `await` inside `write()`.

### Constants and identity
**Source:** `backend/app/config.py:11-13`, `backend/app/db/database.py:15-22`
**Apply to:** all service modules
```python
DEFAULT_USER = "default"
STARTING_CASH = 10000.0
```
Import `DEFAULT_USER`; never hardcode `"default"`. Use `now()` and `new_id()` for timestamps and UUIDs.

### Tracked-ticker set
**Source:** `backend/app/services/tracking.py:7-14` (`wanted_tickers`) plus the new `sync_tracked`
**Apply to:** lifespan start, `execute_trade` `finally`, and Phase 3 watchlist/reset
Tickers reaching the market layer must already be normalised.

### Market layer (do not modify)
**Source:** `backend/app/market/__init__.py` exports `PriceCache`, `create_market_data_source`, `MarketDataSource`.
**Apply to:** consumers only. `backend/app/market/` is locked (Phase 1 decision). Use `cache.get_price`, `cache.update` (tests), `source.validate_ticker`, `source.add_ticker`, `source.remove_ticker`, `source.get_tickers`.

### Logging
**Source:** `backend/app/main.py:14` (`logging.basicConfig(level=logging.INFO)`)
**Apply to:** `pricing.py`, `snapshots.py`
Module-level `logger = logging.getLogger(__name__)`; no secrets, no upstream bodies, no emojis.

### Style
**Source:** all tracked backend modules (docstring on every module and function; short functions)
**Apply to:** all new files. Run `uv run --extra dev ruff check app/ tests/` from `backend/`.

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `backend/app/errors.py` | utility | request-response | No exception handler or error contract exists in tracked code yet. Use the 02-RESEARCH.md Pattern 2 excerpt. |
| `backend/app/services/pricing.py` | service | request-response | No tracked code maps upstream Massive/urllib3 exceptions to HTTP errors. Use the 02-RESEARCH.md `ensure_price` excerpt (Pitfall 3). |

## Metadata

**Analog search scope:** `backend/app/` (main, db, routes, services, market file list), `backend/tests/` (api, db, market, conftest files). `prior-impl/` used only as a port source for excerpts already quoted in 02-RESEARCH.md; it was not read directly in this pass.
**Files scanned:** 14 read in full or in targeted ranges (main.py, database.py, config.py, tracking.py, routes/health.py, tests/api/test_health.py, tests/api/conftest.py, tests/conftest.py, tests/db/test_database.py lines 1-40, and the list of tracked backend files).
**Pattern extraction date:** 2026-11-18

**Not yet read (planner should check before implementing):** `backend/app/market/simulator.py`, `backend/app/market/stream.py`, `backend/app/market/interface.py`, `backend/tests/market/test_models.py`, `backend/tests/market/test_simulator_source.py`. Analog excerpts for `snapshots.py` and the market-style tests are provisional until these are read.
