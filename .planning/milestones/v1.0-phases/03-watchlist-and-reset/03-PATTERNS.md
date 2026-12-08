# Phase 3: Watchlist and Reset - Pattern Map

**Mapped:** 2026-11-19
**Files analyzed:** 9 (5 source, 4 test)
**Analogs found:** 9 / 9

All analogs are git-tracked under `backend/` (verified with `git ls-files`). Phase 2 is now EXECUTED, so the symbols below are real code and the signatures are confirmed. This resolves research assumption A1.

## Confirmed Phase 2 signatures

| Symbol | File | Signature |
|---|---|---|
| `normalize_ticker(raw) -> str` | `backend/app/services/tickers.py:11` | raises `AppError("invalid_ticker")` |
| `ensure_price(ticker, cache, source)` | `backend/app/services/pricing.py:14` | async; returns at once if `ticker in cache` |
| `sync_tracked(db, source)` | `backend/app/services/tracking.py:18` | async |
| `AppError(code, detail)` | `backend/app/errors.py:26` | STATUS already maps `duplicate_watchlist` and `not_in_watchlist` to 400 |
| `db.write()`, `db.query`, `db.query_one`, `db.seed_watchlist()`, `new_id()`, `now()` | `backend/app/db/database.py` | `new_id` and `now` import from `app.db.database` |
| `PriceCache.get(t)`, `get_price`, `remove`, `__contains__` | `backend/app/market/cache.py` | `get` returns `PriceUpdate or None` |
| `PriceUpdate.to_dict()` | `backend/app/market/models.py:51` | keys: ticker, price, previous_price, baseline, timestamp, change, change_percent, daily_change_percent, direction |

Note: the cache check is `ticker in cache` (not `cache.get`).

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match |
|---|---|---|---|---|
| `backend/app/services/watchlist.py` (new) | service | CRUD + request-response | `backend/app/services/portfolio.py` (`execute_trade`) | exact |
| `backend/app/services/reset.py` (new) | service | CRUD (multi-table batch in one txn) | `backend/app/services/portfolio.py` (`execute_trade` write block) | role-match |
| `backend/app/routes/watchlist.py` (new) | route | request-response | `backend/app/routes/portfolio.py` | exact |
| `backend/app/routes/portfolio.py` (edit: add `POST /reset`) | route | request-response | itself (`/trade` handler, lines 31-37) | exact |
| `backend/app/main.py` (edit: include router) | config | wiring | itself (lines 13, 50-51) | exact |
| `backend/tests/services/test_watchlist.py` (new) | test | CRUD | `backend/tests/services/test_portfolio.py` | exact |
| `backend/tests/services/test_reset.py` (new) | test | CRUD | `backend/tests/services/test_portfolio.py` (rollback tests, lines 116-127) | role-match |
| `backend/tests/api/test_watchlist_api.py` (new) | test | request-response | `backend/tests/api/test_portfolio_api.py` | exact |
| `backend/tests/api/test_reset_api.py` (new) | test | request-response | `backend/tests/api/test_portfolio_api.py` | exact |

## Pattern Assignments

### `backend/app/services/watchlist.py` (service, CRUD)

**Analog:** `backend/app/services/portfolio.py`

**Imports** (portfolio.py 11-18; keep only what is needed):
```python
from app.config import DEFAULT_USER
from app.db import Database
from app.db.database import new_id, now
from app.errors import AppError
from app.market import MarketDataSource, PriceCache
from app.services.pricing import ensure_price
from app.services.tickers import normalize_ticker
from app.services.tracking import sync_tracked
```

**Module rule docstring** (portfolio.py 1-5), reuse the wording:
```python
"""...
Rule: inside a `db.write()` block every read goes through the yielded conn,
and in each apply function all reads run before any write.
"""
```

**Core pattern: validate, await before the lock, write, finally re-sync** (portfolio.py 40-56):
```python
ticker = normalize_ticker(ticker)
...
await ensure_price(ticker, cache, source)
try:
    async with db.write() as conn:
        ...reads via conn, then writes...
finally:
    await sync_tracked(db, source)
return trade
```
Apply as: `add_ticker` = normalize, `ensure_price`, `try/write/finally sync_tracked`. `remove_ticker` = normalize, `try/write/finally sync_tracked` (no `ensure_price`).

**conn read helper style** (portfolio.py 62-63): `conn.execute(SQL, (DEFAULT_USER, ticker)).fetchone()`; rows are `sqlite3.Row` (support `row["x"]`). Use `_on_list(conn, ticker)` as in RESEARCH Pattern 2 and raise `AppError("duplicate_watchlist", ...)` / `AppError("not_in_watchlist", ...)` inside the block (same raise-inside-block rollback style as `insufficient_cash`, portfolio.py 64-68).

**Insert style** (seed_watchlist, database.py 73-78):
`"INSERT INTO watchlist (id, user_id, ticker, added_at) VALUES (?, ?, ?, ?)"` with `(new_id(), DEFAULT_USER, ticker, now())`.

**Module-level SQL constants** (portfolio.py 25-29) are the project style for reused SQL; use one for the on-list check.

**list_watchlist** (sync, reader): copy `get_portfolio` style (portfolio.py 151-162): `db.query(SQL, (DEFAULT_USER,))`, plain `def`, takes `(db, cache)`. Build entries from `cache.get(ticker)`; if None return null price fields (Massive before first poll). Use `.to_dict()` keys `price, previous_price, daily_change_percent, direction, timestamp`. Order by `added_at, rowid` (RESEARCH Pitfall 5, A4).

**Gotchas verified in code:** `ensure_price` argument order is `(ticker, cache, source)`; never `db.query` inside `write()`; never await inside `write()`.

---

### `backend/app/services/reset.py` (service, batch in one txn)

**Analog:** `backend/app/services/portfolio.py` `execute_trade` (lines 46-56) for the `try / async with db.write() / finally sync_tracked` shape.

**Core pattern** (RESEARCH Pattern 3, verified against the same Database API):
```python
CLEARED = ("positions", "trades", "portfolio_snapshots", "chat_messages", "watchlist")

async def reset_portfolio(db, source) -> dict:
    try:
        async with db.write() as conn:
            for table in CLEARED:
                conn.execute(f"DELETE FROM {table} WHERE user_id = ?", (DEFAULT_USER,))
            conn.execute("UPDATE users_profile SET cash_balance = ? WHERE id = ?",
                         (STARTING_CASH, DEFAULT_USER))
            db.seed_watchlist()
    finally:
        await sync_tracked(db, source)
    return {"cash_balance": STARTING_CASH}
```
Cash UPDATE style matches portfolio.py 69-71. Constants `DEFAULT_USER`, `STARTING_CASH` come from `app.config`. Do not record a snapshot (A3). Keep the type hints style of `execute_trade` (`db: Database`, `source: MarketDataSource`).

---

### `backend/app/routes/watchlist.py` (route, request-response)

**Analog:** `backend/app/routes/portfolio.py`

**Imports and router** (lines 3-8):
```python
from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.services.portfolio import execute_trade, get_history, get_portfolio

router = APIRouter(prefix="/api/portfolio")
```
Import service functions by name (`from app.services.watchlist import add_ticker, list_watchlist, remove_ticker`), NOT the module. Existing test `test_route_calls_shared_execute_trade` asserts `portfolio_route.execute_trade is portfolio_service.execute_trade`, which requires name imports; WATCH-07 test reuses that style.

**Request model** (lines 11-16): docstring `"""Body of POST /api/watchlist."""`, field `ticker: str`.

**Read handler** (lines 19-22): `async def ... (request: Request) -> ...` returning `list_watchlist(request.app.state.db, request.app.state.cache)`.

**Mutation handler** (lines 31-37):
```python
state = request.app.state
return await execute_trade(
    state.db, state.cache, state.source, body.ticker, body.quantity, body.side
)
```
`DELETE "/{ticker}"` takes `ticker: str` path param and passes through to `remove_ticker`. Use `@router.get("")` so there is no trailing-slash redirect. Handlers carry one-line docstrings. Errors are raised by services; no try/except in routes.

---

### `backend/app/routes/portfolio.py` (edit)

Add import `from app.services.reset import reset_portfolio` and:
```python
@router.post("/reset")
async def reset(request: Request) -> dict:
    """Reset cash, positions, trades, snapshots, chat and watchlist."""
    state = request.app.state
    return await reset_portfolio(state.db, state.source)
```
Append after `/trade`, same decorator and docstring style.

---

### `backend/app/main.py` (edit)

Line 13: `from app.routes import health, portfolio` becomes `from app.routes import health, portfolio, watchlist`.
Lines 50-51 pattern: add `app.include_router(watchlist.router)` after `app.include_router(portfolio.router)`. Lifespan already sets `app.state.cache/source/db`; no other change.

---

### `backend/tests/services/test_watchlist.py` and `test_reset.py` (service tests)

**Analog:** `backend/tests/services/test_portfolio.py`

**Fixtures** (from `backend/tests/services/conftest.py`): `db` (temp initialised Database), `cache` (bare PriceCache), `source` (FrozenSource on that cache via `make_source`). `asyncio_mode = "auto"`, so plain `async def test_...`.

**Header and helpers style** (test_portfolio.py 1-44): module docstring, small helper functions such as `cash(db)`, `position(db, ticker)`, `db.query_one("SELECT COUNT(*) FROM ...")[0]`. Write equivalents like `watch_tickers(db)` and `tracked(source)`.

**Error assertion style** (test_portfolio.py ~133):
```python
with pytest.raises(AppError) as exc:
    await ...
assert exc.value.code == "..."
```

**Rollback test pattern** (test_portfolio.py 116-127), use for reset atomicity and failed-add untracking:
```python
def boom(*args, **kwargs):
    raise RuntimeError("insert boom")

monkeypatch.setattr(portfolio, "insert_trade", boom)
with pytest.raises(RuntimeError, match="insert boom"):
    await trade(db, cache, source, "buy", 10)
assert cash(db) == pytest.approx(10000.0)
```
For watchlist: `monkeypatch.setattr(watchlist_service, "new_id", boom)` (requires `new_id` imported by name into the module, as in the skeleton). For reset: `monkeypatch.setattr(db, "seed_watchlist", boom)` (instance attribute).

**Tracking assertions (FrozenSource):** assert `source.get_tickers()` membership and `ticker in cache`. `FrozenSource.add_ticker` seeds only if absent and `remove_ticker` calls `cache.remove`. `validate_ticker` always returns True and adds the ticker, so for the `unknown_ticker` case monkeypatch `source.validate_ticker` to return False (see `AsyncMock` use in test_portfolio_api.py line 3). To make `sync_tracked` meaningful in service tests, first `await source.start(sorted(wanted_tickers(db)))` or call `sync_tracked(db, source)`; `db.init()` seeds the watchlist but does not start the source.

For WATCH-05, set `cache.update("AAPL", 100.0)`, `execute_trade(...)` buy, then `remove_ticker`; assert position row remains and `"AAPL" in source.get_tickers()`.

---

### `backend/tests/api/test_watchlist_api.py` and `test_reset_api.py` (API tests)

**Analog:** `backend/tests/api/test_portfolio_api.py`

**Fixture:** `frozen_client` (`tests/api/conftest.py:26-36`): real app, FrozenSource (AAPL 100.0, others 100.0 by default), interval 3600, startup snapshot awaited. Access `frozen_client.app.state.db / .cache / .source`. Tests are sync `def` using `TestClient`.

**Style excerpts** (test_portfolio_api.py):
```python
def snapshot_count(client) -> int:
    return client.app.state.db.query_one("SELECT COUNT(*) FROM portfolio_snapshots")[0]

response = frozen_client.post("/api/portfolio/trade", json={...})
assert response.status_code == 200
body = response.json()
assert set(body) == {...}
```
Error-body assertion: `response.json() == {"error": "<code>", "detail": ...}` or check `["error"]` and the status (400/404).

**Shared-service test** (WATCH-07, line 29-30 style):
```python
from app.routes import watchlist as watchlist_route
from app.services import watchlist as watchlist_service

def test_route_calls_shared_add_ticker():
    assert watchlist_route.add_ticker is watchlist_service.add_ticker
```
Same for `remove_ticker`, `list_watchlist`, and `portfolio_route.reset_portfolio is reset_service.reset_portfolio`.

**Route-count test:** research flags `tests/api/test_health.py::test_exactly_one_api_route`. Check its current assertion before editing; do not hard-code a list that breaks (Pitfall 8).

**Unknown-ticker API test:** `monkeypatch.setattr(frozen_client.app.state.source, "validate_ticker", AsyncMock(return_value=False))` then POST a ticker not in cache; expect 404 `unknown_ticker`. Market failure test: see how test_portfolio_api.py raises `BadResponse`/`MaxRetryError` through `AsyncMock(side_effect=...)` for 502.

Unique basenames are required (no `__init__.py` in test subdirs): the four names above do not collide with existing `test_portfolio_api.py`, `test_portfolio_read_api.py`, `test_portfolio_history_api.py`, `test_errors.py`, `test_health.py`, `test_portfolio.py`, `test_tickers.py`, `test_snapshots.py`, `test_history.py`, `test_valuation.py`, `test_database.py`.

## Shared Patterns

### Validate, await outside lock, write, finally re-sync
**Source:** `backend/app/services/portfolio.py:40-56`
**Apply to:** `add_ticker`, `remove_ticker`, `reset_portfolio`
All awaits (`ensure_price`) before the lock; inside `db.write()` read only via `conn`, all reads before writes, no await; `sync_tracked` in `finally` after the block.

### Error contract
**Source:** `backend/app/errors.py:12-37`
**Apply to:** all services; routes never catch. Raise `AppError(code, detail)`; the handler renders `{"error": code, "detail": detail}` with `STATUS[code]`. No `STATUS` change needed.

### Thin route reading `request.app.state`
**Source:** `backend/app/routes/portfolio.py:31-37`
**Apply to:** all new handlers; pass `state.db, state.cache, state.source` as the service needs.

### Single user constant
**Source:** `app.config.DEFAULT_USER` used in every SQL parameter tuple (portfolio.py 26-29).

## No Analog Found

None. Closest-to-novel items, covered by RESEARCH instead of an analog: multi-table `DELETE` loop over a constant tuple (`CLEARED`) and the null-price list entry for an uncached ticker (Massive).

## Metadata

**Analog search scope:** `backend/app/services`, `backend/app/routes`, `backend/app/errors.py`, `backend/app/main.py`, `backend/tests/{conftest.py,api,services}`
**Files scanned:** ~20 tracked files (`git ls-files app tests`)
**Pattern extraction date:** 2026-11-19
