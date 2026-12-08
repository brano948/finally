# Phase 2: Portfolio, Trading and Snapshots - Research

**Researched:** 2026-11-18
**Domain:** FastAPI service layer on stdlib SQLite (market-order trades, portfolio valuation, value history, background snapshot task), brownfield on the Phase 1 skeleton
**Confidence:** HIGH (all in-repo claims read this session; behavioural claims proven by probes run this session; no new libraries)

<user_constraints>
## User Constraints (from CONTEXT.md)

No CONTEXT.md exists for this phase. The user chose to plan from research and requirements only. The binding inputs are therefore the Phase 2 success criteria (ROADMAP.md), the 19 requirement IDs below (REQUIREMENTS.md), `planning/PLAN.md` (imported by `./CLAUDE.md`), and the project/global CLAUDE.md directives.

### Locked Decisions
- Treat ROADMAP.md Phase 2 success criteria 1-5 and FOUND-05, API-01, API-02, TRADE-01..10, PORT-01..03, SNAP-01, SNAP-02, TEST-02 as locked.
- `backend/app/market/` is validated and MUST NOT be changed (Phase 1 locked decision, still in force).
- Never `git add -A` (stray `NUL` file at repo root); stage by explicit path.

### Claude's Discretion
- Internal structure of the service modules, response rounding, the price-missing valuation fallback, snapshot start behaviour, and how far the error handlers reach beyond the 9 contract codes.

### Deferred Ideas (OUT OF SCOPE)
- Watchlist endpoints, reset (`POST /api/portfolio/reset`), `CHAT-08` (Phase 3); SSE (Phase 4); frontend (Phase 5); chat/LLM (Phase 6); container/E2E (Phase 7).
- HIST-01 (pruning snapshots older than 24 h) is v2.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| FOUND-05 | On shutdown the snapshot task is cancelled and awaited before the market source stops and the database closes | Lifespan pattern (Pattern 1); cancel-safety analysis (Pitfall 7); shutdown test |
| API-01 | Every error response has `{"error","detail"}` | `AppError` handler plus `RequestValidationError` and `StarletteHTTPException` handlers (Pattern 2); default 404/405 bodies violate API-01 today (probe) |
| API-02 | Code to HTTP status map (400/404/502/503) | STATUS dict (Code Examples); Massive 429/network failures raise `MaxRetryError`, not `BadResponse` (Pitfall 3) |
| TRADE-01 | `POST /api/portfolio/trade` fills at cache price, returns the trade | `execute_trade` skeleton; route model |
| TRADE-02 | Ticker trimmed, uppercased, 1-5 chars of A-Z . - | `normalize_ticker`; unicode case-fold trap (Pitfall 5) |
| TRADE-03 | Quantity > 0, rounded to 4 dp | `normalize_quantity`; NaN/inf trap (Pitfall 4) |
| TRADE-04 | Insufficient cash rejected, nothing changes | In-block read through `conn`; rollback test |
| TRADE-05 | Oversell / no position rejected, no shorts | `apply_sell` |
| TRADE-06 | Weighted avg_cost on buy, unchanged on sell | Formula and worked numbers (Validation Architecture) |
| TRADE-07 | Full sell deletes the position row | `apply_sell`; compare 4 dp rounded values |
| TRADE-08 | Cash, position, trade insert in one transaction under the write lock | `db.write()`; read through yielded `conn` |
| TRADE-09 | Any ticker with a price tradable; Massive no-quote -> 404 | `ensure_price`; `sync_tracked` restoration (Pitfall 2) |
| TRADE-10 | REST and LLM share `execute_trade` | Service takes raw ticker/quantity/side and normalises itself |
| PORT-01 | `GET /api/portfolio` shape | Response shape section; naming conflict flagged (A1) |
| PORT-02 | total_value, unrealized_pnl, pct_change formulas | `get_portfolio`; `pct_change` is a fraction per the literal formula (A1) |
| PORT-03 | `GET /api/portfolio/history`, last 24 h, oldest first | `get_history`; ISO ordering verified |
| SNAP-01 | Snapshot every 30 s | `snapshot_loop`; interval must be read at call time (Pitfall 8) |
| SNAP-02 | Snapshot right after each trade | `record_snapshot` after commit |
| TEST-02 | Portfolio unit tests | Test map with hand-calculated numbers |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

- Be simple; small incremental steps; validate each increment. Do not over-engineer; no defensive programming; exception handling only where needed.
- Identify root cause before fixing; prove with evidence (this research proved the STATE.md blocker, see below).
- `uv` only: `uv run ...`, `uv add ...`, never `python3` / `pip`. Run backend commands from `backend/`: `uv run --extra dev pytest`, `uv run --extra dev ruff check app/ tests/`.
- Latest library APIs. No new libraries are needed in this phase.
- Short modules, short functions, clear names; sparing comments outside docstrings; clear concise docstrings.
- No emojis in code, prints or logging. Keep README concise.
- `backend/CLAUDE.md`: tickers reaching the market layer are already normalised; only call `remove_ticker` when a ticker is on neither the watchlist nor positions; `validate_ticker` -> False is `unknown_ticker` (404), other Massive failures must map to 502/503, not 404.
- PLAN.md: single write lock, one transaction per trade; `DEFAULT_USER` constant only; single uvicorn worker; market orders only.

## Summary

Phase 2 is a service-layer build on a solid Phase 1 base: `Database.write()` (lock plus one transaction), a separate WAL read connection, the lifespan that owns `cache`, `source` and `db`, and the untouched market layer. An earlier uncommitted implementation exists in gitignored `prior-impl/` (`services/portfolio.py`, `snapshots.py`, `errors.py`, `tickers.py`, `pricing.py`, `routes/portfolio.py`). It is a good starting skeleton and its trade logic is sound, but it was written against the pre-WR-02 database and has six real defects that this research found by probing: (1) it reads through `db.query()` inside `write()`, which now returns pre-transaction data; (2) it never re-syncs tracked tickers because Phase 1 deleted `sync_tracked`; (3) it maps only `BadResponse` to 502, so Massive 429s and network failures become HTTP 500; (4) a `NaN` quantity passes validation and crashes the trade with an `IntegrityError` (500); (5) the ticker check accepts non-ASCII letters that upper-case into ASCII (`ß` -> `SS`); (6) its `snapshot_loop` cancel is never awaited and the interval is bound at definition time, so it cannot be tested or shut down cleanly.

The STATE.md blocker is **confirmed**, with a precise scope (see "Blocker verdict"). It is a deliberate consequence of the Phase 1 WR-02 fix, not a bug: `db.query()` uses the separate reader connection and sees only committed data. The rule for Phase 2: every read that decides or follows a write inside a `db.write()` block goes through the yielded `conn`; reads outside a block (`GET /api/portfolio`, history, the snapshot value) use `db.query()` and see committed state only.

**Primary recommendation:** Port the prior-impl service shape, rewrite the in-block reads onto `conn`, restore `sync_tracked`, harden validation (`isfinite`, ASCII-before-upper), map `BadResponse` and `urllib3.exceptions.HTTPError` to 502, add a `StarletteHTTPException` handler so API-01 holds for 404/405, and make the lifespan cancel-and-await the snapshot task before `source.stop()` and `db.close()`. Test the math with a bare `PriceCache` (no moving simulator) and hand-calculated numbers.

## Blocker verdict (STATE.md line 86)

STATE.md claim: "Inside a `db.write()` block, `db.query()` returns pre-transaction data; read through the `conn` that `write()` yields" [VERIFIED: .planning/STATE.md:86].

**Verdict: CONFIRMED, with a precision.** Evidence (probe run this session against the real `Database`):

```
db.query inside write: 10000.0 | conn inside write: 5.0
db.query after commit: 5.0
```

Cause, read from source [VERIFIED: backend/app/db/database.py:36-38, 80-82, 88-98]:
- `self.conn = self.connect(path)` / `self.reader = self.connect(path)` : two connections on one WAL file.
- `return self.reader.execute(sql, params).fetchall()` : `query()` uses the reader.
- `write()` does `self.conn.execute("BEGIN")` then `yield self.conn`.
- Regression test already exists [VERIFIED: backend/tests/db/test_database.py:227-234] `test_reads_ignore_uncommitted_write_in_flight` (`assert cash == 10000.0` while a write is open).

Precision: because the write lock is held, reader state at block entry equals `conn` state at block entry. A `db.query()` issued **before the block's first write** returns the correct value; one issued **after any write in the same block** is stale. The prior implementation does exactly that: `apply_buy` calls `get_cash(db)` then writes cash, then `find_position(db, ...)` [VERIFIED: prior-impl/backend/app/services/portfolio.py:91, 97-100]. It happens to work for a first trade, but it relies on ordering. **Rule for plans: inside `async with db.write() as conn:`, read only through `conn.execute(...)`.**

Related refutation to note: CONCERNS.md says "Reads are outside the write lock (race in trades)" and "Safe today because there is a single shared connection" [VERIFIED: .planning/codebase/CONCERNS.md:23-27]. That was written for the old single-connection design and is now outdated: the connection model changed in Phase 1 (WR-02 fix). With `conn` reads inside the lock, the check-then-write is atomic with respect to all other writers.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Trade validation and execution | API / Backend (service layer) | Database / Storage | One service function shared by REST and chat (TRADE-10); transaction lives in SQLite |
| Price source for fills | API / Backend (in-memory `PriceCache`) | - | Spec: fills use the server cache price, never a client price |
| Portfolio valuation | API / Backend | Database / Storage | Cash and positions from SQLite, prices from cache, computed per request |
| Snapshot recording | API / Backend (background task) | Database / Storage | In-process task; single worker is mandatory |
| Error contract | API / Backend | - | FastAPI exception handlers produce the body |
| Ticker tracking sync | API / Backend | Market layer | `sync_tracked` keeps the source on watchlist plus positions |

## Standard Stack

No new libraries. Everything needed is already locked and installed.

### Core
| Library | Version (locked) | Purpose | Why Standard |
|---------|------------------|---------|--------------|
| fastapi | 0.128.7 | Routes, exception handlers, lifespan | Fixed by PLAN.md [VERIFIED: backend/uv.lock `name = "fastapi"` `version = "0.128.7"`] |
| pydantic | 2.12.5 | Request body model (`TradeRequest`) | Ships with FastAPI [VERIFIED: backend/uv.lock] |
| sqlite3 (stdlib) | Python 3.12.14 | Persistence via existing `Database` | Phase 1 decision; no aiosqlite |
| massive | 2.2.0 | Only for exception types in `pricing.py` | Already used by the market layer [VERIFIED: backend/uv.lock] |
| urllib3 | 2.6.3 (transitive via massive) | `urllib3.exceptions.HTTPError` (parent of `MaxRetryError`) | Massive raises it on 429/network failure (Pitfall 3) [VERIFIED: backend/uv.lock `name = "urllib3"` `version = "2.6.3"`] |

### Supporting (dev extra, already present)
| Library | Version | Purpose |
|---------|---------|---------|
| pytest | 9.0.2 | Tests [VERIFIED: uv pip list] |
| pytest-asyncio | 1.3.0 | `asyncio_mode = "auto"` already configured [VERIFIED: backend/pyproject.toml:37] |
| httpx | 0.28.1 | Starlette `TestClient` |
| ruff | 0.15.0 | Lint, rules E F I N W [VERIFIED: backend/pyproject.toml:44-46] |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `Decimal` money math | float REAL | Schema columns are `REAL` [VERIFIED: backend/app/db/schema.sql:4,18,19,28,29,35]; float with 4 dp quantity and 2 dp cache price is adequate; Decimal would need a schema change. Stay with float |
| `asyncio.to_thread` for sqlite | blocking calls on the loop | Single-user scale; Phase 1 decision. Do not add threads (they would break the "no await inside `write()`" rule) |

**Installation:** none. `uv sync --extra dev` is already satisfied.

**Version verification:** versions above are the locked set read from `backend/uv.lock` and `uv pip list` this session. No upgrade is part of this phase.

## Package Legitimacy Audit

No external packages are installed in this phase. `urllib3` is imported only for its exception class; it is a declared dependency of `massive` and is already in `uv.lock` (2.6.3), so no new install and no checkpoint is needed.

**Packages removed due to SLOP verdict:** none.
**Packages flagged as suspicious SUS:** none (nothing new).

## Architecture Patterns

### System Architecture Diagram

```
HTTP client
  |  POST /api/portfolio/trade {ticker, quantity, side}
  v
FastAPI route (routes/portfolio.py)  --- body validation (pydantic) --> 400 invalid_request
  |
  v
services.portfolio.execute_trade(db, cache, source, ticker, quantity, side)   <-- also called by chat (Phase 6)
  |  1. normalize_ticker / normalize_quantity / side check   --> 400 invalid_ticker | invalid_quantity | invalid_request
  |  2. ensure_price(): cache hit? else source.validate_ticker()  (network, OUTSIDE the lock)
  |        False -> 404 unknown_ticker ; BadResponse/HTTPError -> 502 market_unavailable
  |  3. async with db.write() as conn:           (one lock, one transaction, NO await inside)
  |        price = cache.get_price(ticker)       fill price, read synchronously
  |        read cash / position through conn  -> apply_buy | apply_sell -> insert trade row
  |        400 insufficient_cash | insufficient_shares -> ROLLBACK, nothing changed
  |  4. finally: sync_tracked(db, source)        source tracks watchlist U positions
  |  5. record_snapshot(db, cache)               second write (SNAP-02), value from committed state
  v
{id, ticker, side, quantity, price, executed_at}

Background (lifespan): snapshot_loop(db, cache, interval) -> record_snapshot every 30 s
  start: after source.start(); stop: cancel + await BEFORE source.stop() and db.close()

GET /api/portfolio -> get_portfolio(db, cache): reader connection (committed) + cache prices
GET /api/portfolio/history -> get_history(db): snapshots since now-24h, ORDER BY recorded_at
```

### Recommended Project Structure
```
backend/app/
├── errors.py            # AppError, STATUS map, three exception handlers   (restore from prior-impl, extend)
├── main.py              # + handlers, + portfolio router, + snapshot task in lifespan
├── routes/portfolio.py  # GET /api/portfolio, POST /trade, GET /history    (reset is Phase 3)
├── services/
│   ├── tickers.py       # normalize_ticker, normalize_quantity
│   ├── pricing.py       # ensure_price (validate unseen tickers, map upstream errors)
│   ├── tracking.py      # wanted_tickers (exists) + sync_tracked (restore)
│   ├── portfolio.py     # get_portfolio, execute_trade, record_snapshot, get_history
│   └── snapshots.py     # snapshot_loop
backend/tests/
├── services/test_portfolio.py   # TEST-02 unit tests, bare PriceCache
├── services/test_tickers.py     # normalisation
├── services/test_snapshots.py   # loop + cancellation
├── api/test_portfolio_api.py    # status codes, shapes, error bodies
└── api/test_errors.py           # API-01 for 404/405/422
```
Test file basenames must be unique: `tests/api`, `tests/db`, `tests/services` have no `__init__.py` (only `tests/__init__.py` and `tests/market/__init__.py` exist) [VERIFIED: find tests -name __init__.py], and two files with the same basename in such folders fail collection (probe output: `Interrupted: 1 error during collection`, "use a unique basename for your test file modules").

### Pattern 1: Lifespan with snapshot task (FOUND-05, also closes Phase 1 W-1)
**What:** create the task after `source.start()`, cancel and await it first in `finally`, then stop the source, then close the DB. Put `db.init()` inside the `try` so a failed init no longer leaks connections (Phase 1 verification W-1 recommends this "before Phase 2 builds on the lifespan" [VERIFIED: 01-VERIFICATION.md:138]).
**When to use:** the only lifespan; keep one `try/finally`.
```python
# Source: Phase 1 lifespan (backend/app/main.py:18-30) extended; interface says stop() is idempotent
@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.cache = PriceCache()
    app.state.source = create_market_data_source(app.state.cache)
    db = Database(db_path())
    app.state.db = db
    task = None
    try:
        db.init()
        await app.state.source.start(sorted(wanted_tickers(db)))
        task = asyncio.create_task(
            snapshot_loop(db, app.state.cache, snapshots.INTERVAL_SECONDS), name="snapshots"
        )
        app.state.snapshot_task = task
        yield
    finally:
        if task:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        await app.state.source.stop()
        db.close()
```
`MarketDataSource.stop` is documented "Stop the background task. Idempotent." [VERIFIED: backend/app/market/interface.py:34-36] so calling it when `start()` raised is safe. The existing failure test patches `app.main.create_market_data_source` with an `AsyncMock` whose `start` raises [VERIFIED: backend/tests/api/test_health.py:68-81]; with the structure above `task` stays `None`, the test still passes.

### Pattern 2: Error contract (API-01, API-02)
**What:** one `AppError(code, detail)`, a STATUS map, and three handlers: `AppError`, `RequestValidationError` (-> 400 `invalid_request`), `StarletteHTTPException` (so default 404/405 also carry `{"error","detail"}`).
**Evidence:** FastAPI default for an unknown path is `{'detail': 'Not Found'}` and for a wrong method `{'detail': 'Method Not Allowed'}`; with the handler registered at app construction they become `{'error': 'not_found', 'detail': 'Not Found'}` and `{'error': 'http_error', ...}` [VERIFIED: probe run this session]. A `RequestValidationError` handler turns a missing field into `400 invalid_request` [VERIFIED: probe: `422-> 400 invalid_request`]. Register handlers in `create_app()` (before the app is served), not after a `TestClient` exists: a first probe reused an app after the middleware stack was built and the handler did not apply.
**Discretion:** code names for 404/405 (`not_found`, `method_not_allowed`) extend the contract; the frontend should treat any unknown code as a generic error. A catch-all `Exception` -> 500 `internal_error` handler is optional (note `TestClient` re-raises server exceptions by default, so it is only observable with `raise_server_exceptions=False`).

### Pattern 3: Reads inside `write()` go through `conn`
```python
# Source: backend/app/db/database.py:88-98 (write yields self.conn) + probe in "Blocker verdict"
async with db.write() as conn:
    price = cache.get_price(ticker)                      # sync, no await between this and the writes
    cash = conn.execute(
        "SELECT cash_balance FROM users_profile WHERE id = ?", (DEFAULT_USER,)
    ).fetchone()[0]
    pos = conn.execute(
        "SELECT id, quantity, avg_cost FROM positions WHERE user_id = ? AND ticker = ?",
        (DEFAULT_USER, ticker),
    ).fetchone()
    ...                                                   # UPDATE / INSERT / DELETE on conn
```
Never `await` inside the block: with `yield self.conn` and autocommit mode, an await keeps the transaction open while the loop serves readers (Phase 1 review WR-02 fix advice: "Do not await inside `write()` blocks" [VERIFIED: 01-REVIEW.md:69]).

### Pattern 4: Trade flow ordering
Normalise -> `ensure_price` (may await network, outside the lock) -> `write()` block with the fill price read synchronously from the cache -> `finally: sync_tracked` -> `record_snapshot`. The `finally` re-sync matters because `validate_ticker` adds a ticker to the source even when the trade is then rejected: "Callers that do not keep the ticker (e.g. a rejected trade) re-sync the tracked set afterwards" [VERIFIED: backend/app/market/interface.py:50-53].

### Anti-Patterns to Avoid
- **`db.query()` inside `write()`:** stale after any write in the block (proven).
- **`await` inside `write()`:** holds the transaction open across loop turns; resolve prices first.
- **Binding the snapshot interval as a default argument** (`interval=INTERVAL_SECONDS`): captured at definition, cannot be monkeypatched in tests (Pitfall 8).
- **Testing math against the live simulator cache:** the simulator rewrites prices every ~500 ms, so a hand calculation is not reproducible. Use a bare `PriceCache()`.
- **Rounding stored values:** store full-precision floats; round only for display in the response (except quantity: 4 dp is part of the contract).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Atomic trade | Manual BEGIN/COMMIT in services | `Database.write()` | Already handles rollback, failed COMMIT, lock; tested in Phase 1 |
| Body validation | `json.loads` and manual type checks | Pydantic `TradeRequest` + `RequestValidationError` handler | Missing/mis-typed fields handled uniformly |
| UUID / timestamps | New helpers | `new_id()` and `now()` from `app.db.database` [VERIFIED: database.py:15-22] | Same ISO format used by the 24 h filter |
| Price source | Direct calls to Massive | `source.validate_ticker()` | Contract guarantees a cached price on True |
| Ticker tracking | Ad hoc add/remove calls | One `sync_tracked(db, source)` | Fragile area per CONCERNS.md; one place to get it right |
| Shutdown ordering | Custom signal handling | Lifespan `finally` | Uvicorn drives it |

**Key insight:** the transaction, lock, read isolation and price contract already exist. Phase 2 is business rules plus wiring; any new concurrency primitive is a smell.

## Common Pitfalls

### Pitfall 1: Stale read inside the write block
**What goes wrong:** `get_cash(db)` / `find_position(db)` after a write in the same block returns old data (cash check passes against pre-trade cash, weighted average uses the old row).
**Why:** reader connection sees committed data only (Blocker verdict). **How to avoid:** all in-block reads via `conn`. **Warning signs:** a test that does two writes in one block or a buy that re-reads the position after crediting cash.

### Pitfall 2: Tracked set drifts without `sync_tracked`
**What goes wrong:** Phase 1 deleted `sync_tracked` [VERIFIED: backend/app/services/tracking.py:7-14 has only `wanted_tickers`]; the prior code had it [VERIFIED: prior-impl/backend/app/services/tracking.py:18-25]. Without it: (a) a rejected trade of a new ticker leaves it tracked forever; (b) after a full sell of an off-watchlist ticker the source keeps polling it (free-tier Massive budget is 4 of 5 calls/min); (c) positions in Massive mode lose prices if anything removes the ticker.
**How to avoid:** restore `sync_tracked` (add wanted-not-tracked, remove tracked-not-wanted) and call it in a `finally` after the write block. Reuse in Phase 3 for watchlist and reset.
**Residual race (benign):** trade A validates a new ticker (source adds it), trade B's sync runs before A's commit and removes it (not yet wanted); A's block then finds no cached price. Handled by reading the price inside the block and raising `market_unavailable` if `None`. Data cannot be corrupted; the user retries. A shared lock is not needed in Phase 2.

### Pitfall 3: Massive failures other than `BadResponse` become HTTP 500
**What goes wrong:** the prior `ensure_price` catches only `BadResponse`. Probed against a local HTTP server and the real `RESTClient` (massive 2.2.0):
```
429 -> urllib3.exceptions.MaxRetryError
401 -> massive.exceptions.BadResponse
403 -> massive.exceptions.BadResponse
404 -> massive.exceptions.BadResponse
refused -> urllib3.exceptions.MaxRetryError
```
[VERIFIED: probe run this session]. 429 is in the client's retry `status_forcelist` [VERIFIED: massive/rest/base.py `status_forcelist=[413, 429, 499, 500, 502, 503, 504]`], so after retries it surfaces as `MaxRetryError`, a subclass of `urllib3.exceptions.HTTPError` [VERIFIED: probe `MaxRetryError is HTTPError: True`]. `BadResponse` is a bare `Exception` subclass [VERIFIED: massive/exceptions.py].
**How to avoid:** `except (BadResponse, HTTPError)` -> `AppError("market_unavailable", <generic text>)`, log the exception, do not echo the upstream body. `validate_ticker` already converts a body containing `NOT_FOUND` into `False` [VERIFIED: backend/app/market/massive_client.py:155-159]. Note the call runs in `asyncio.to_thread`, so a slow retry/backoff blocks only that request.
**Test:** `monkeypatch.setattr(source, "validate_ticker", AsyncMock(side_effect=BadResponse(...)))` and a second with `MaxRetryError(None, "/x")`; assert 502 and the body.

### Pitfall 4: `NaN` quantity crashes the trade
**What goes wrong:** pydantic `float` accepts `NaN` in JSON (`{"quantity": NaN}` -> HTTP 200 reaches the handler), and `round(nan, 4) <= 0` is `False`, so the guard passes; `nan * price` makes cash `NaN`, which SQLite stores as `NULL` -> `IntegrityError: NOT NULL constraint failed: users_profile.cash_balance` -> 500. The transaction rolls back (cash stays 10000.0), but the client gets a 500 [VERIFIED: probes run this session].
**How to avoid:** in `normalize_quantity`: `quantity = round(float(raw), 4)`; `if not math.isfinite(quantity) or quantity <= 0: raise AppError("invalid_quantity", ...)`. Rounding first also makes `0.00001` (rounds to 0.0) an `invalid_quantity`, which is the intended reading of "greater than 0 ... rounded to 4 decimals". Do not use `Field(allow_inf_nan=False)` for this: it would return `invalid_request` instead of the contractual `invalid_quantity` (pydantic does reject it with `finite_number`, verified, but the code would be wrong).

### Pitfall 5: Unicode case folding passes the ticker regex
**What goes wrong:** `"ß".upper() == "SS"` and `"ﬁ".upper() == "FI"` [VERIFIED: probe run this session], so `.strip().upper()` followed by `[A-Z.\-]{1,5}` accepts `ß` as ticker `SS`.
**How to avoid:** validate the stripped string with explicit ASCII ranges first, then upper-case: `re.fullmatch(r"[A-Za-z.\-]{1,5}", stripped)`; use `fullmatch` (not `^...$`, where `$` also matches before a trailing newline). `str.strip()` already handles the padded ` aapl ` case.

### Pitfall 6: Float comparisons at the edges
**What goes wrong:** a buy that spends exactly all cash can fail on `cost > cash` by 1e-12, and `held - quantity` can leave `1e-17` instead of `0`, so a "full sell" keeps a dust row.
**How to avoid:** quantities are stored rounded to 4 dp, so compare them exactly after rounding (`remaining = round(held - quantity, 4)`; delete when `remaining == 0`; oversell when `quantity > held`). For cash use a small tolerance (`cost > cash + 1e-6`, as the prior code did). Round new total quantity on buy: `round(old + qty, 4)`. The cache already rounds prices to 2 dp [VERIFIED: backend/app/market/cache.py:36 `price = round(price, 2)`], so cost = 4 dp quantity x 2 dp price.

### Pitfall 7: Cancelling the snapshot task mid-write
**What goes wrong (prior code):** `task.cancel()` was never awaited [VERIFIED: prior-impl/backend/app/main.py:31-34; CONCERNS.md "Snapshot loop is not cancelled cleanly"], so the DB could close under a running write.
**Analysis:** `record_snapshot` has no `await` between acquiring the lock and `COMMIT` (sqlite calls are synchronous), so cancellation can only land at `await lock.acquire()` or at the `asyncio.sleep`. `write()` also rolls back on `BaseException` [VERIFIED: database.py:96-98]. The fix is purely lifecycle ordering (Pattern 1).
**Test:** after the `with TestClient(app)` exits, `assert app.state.snapshot_task.cancelled()` and the DB is closed.

### Pitfall 8: Snapshot interval cannot be tested if bound at definition
`async def snapshot_loop(db, cache, interval: float = INTERVAL_SECONDS)` freezes 30.0. Read `snapshots.INTERVAL_SECONDS` at the call site in the lifespan (Pattern 1) so tests can `monkeypatch.setattr("app.services.snapshots.INTERVAL_SECONDS", 0.05)` before creating the app, and unit-test the loop directly with `interval=0.01`.

### Pitfall 9: Startup snapshot shifts history counts in API tests
If the loop snapshots immediately (recommended), every `TestClient` run starts with one history row. Assert deltas around a trade (`len_after - len_before >= 1`), never absolute counts, and test the periodic behaviour with the unit-level loop and a tiny interval.

### Pitfall 10: Moving simulator prices break hand calculations at API level
Use a frozen source for API tests (below). Also remember `cache.update` sets `previous_price` and keeps the prior baseline; a bare `PriceCache` has no background writer.

## Code Examples

### Error module (restore from prior-impl, add `invalid_request`)
```python
# Source: prior-impl/backend/app/errors.py:6-30 (read this session) + REQUIREMENTS API-02
STATUS = {
    "invalid_ticker": 400, "invalid_quantity": 400, "invalid_request": 400,
    "insufficient_cash": 400, "insufficient_shares": 400,
    "duplicate_watchlist": 400, "not_in_watchlist": 400,
    "unknown_ticker": 404, "market_unavailable": 502, "chat_unavailable": 503,
}

class AppError(Exception):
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
```
Register with `app.add_exception_handler(AppError, ...)`, `(RequestValidationError, ...)`, `(StarletteHTTPException, ...)` (import from `starlette.exceptions`) inside `create_app()`.

### Normalisation
```python
# Source: prior-impl tickers.py:7-26, hardened for Pitfalls 4 and 5
TICKER_RE = re.compile(r"[A-Za-z.\-]{1,5}")

def normalize_ticker(raw: str) -> str:
    stripped = (raw or "").strip()
    if not TICKER_RE.fullmatch(stripped):
        raise AppError("invalid_ticker", f"'{raw}' is not a valid ticker")
    return stripped.upper()

def normalize_quantity(raw: float) -> float:
    try:
        quantity = round(float(raw), 4)
    except (TypeError, ValueError):
        raise AppError("invalid_quantity", f"'{raw}' is not a number") from None
    if not math.isfinite(quantity) or quantity <= 0:
        raise AppError("invalid_quantity", "quantity must be a finite number greater than 0")
    return quantity
```
(`round(float("inf"), 4)` returns `inf`; `round(float("nan"), 4)` returns `nan` [VERIFIED: probe: `accepted quantity: nan`], so both reach the `isfinite` check.)

### Trade service skeleton
```python
# Source: prior-impl portfolio.py:57-133 re-based on conn reads (Pattern 3)
SIDES = ("buy", "sell")
EPSILON = 1e-6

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


def apply_buy(conn, ticker, quantity, price) -> None:
    cost = quantity * price
    cash = conn.execute("SELECT cash_balance FROM users_profile WHERE id = ?", (DEFAULT_USER,)).fetchone()[0]
    if cost > cash + EPSILON:
        raise AppError("insufficient_cash", f"buying {quantity} {ticker} costs ${cost:.2f}, cash is ${cash:.2f}")
    conn.execute("UPDATE users_profile SET cash_balance = ? WHERE id = ?", (cash - cost, DEFAULT_USER))
    pos = find_position(conn, ticker)
    if pos:
        total = round(pos["quantity"] + quantity, 4)
        avg = (pos["quantity"] * pos["avg_cost"] + cost) / total
        conn.execute("UPDATE positions SET quantity = ?, avg_cost = ?, updated_at = ? WHERE id = ?",
                     (total, avg, now(), pos["id"]))
    else:
        conn.execute("INSERT INTO positions (id, user_id, ticker, quantity, avg_cost, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                     (new_id(), DEFAULT_USER, ticker, quantity, price, now()))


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
        conn.execute("UPDATE positions SET quantity = ?, updated_at = ? WHERE id = ?", (remaining, now(), pos["id"]))
```
`find_position(conn, ticker)` is the same `SELECT id, quantity, avg_cost FROM positions WHERE user_id = ? AND ticker = ?` run on `conn`. `avg_cost` is untouched on sell (TRADE-06). The `insert_trade` helper inserts into `trades (id, user_id, ticker, side, quantity, price, executed_at)` [VERIFIED: backend/app/db/schema.sql:23-31] and returns `{id, ticker, side, quantity, price, executed_at}`.

### `ensure_price` with full error mapping
```python
async def ensure_price(ticker, cache, source) -> None:
    """Make sure the ticker has a cached price; validate unseen tickers with the source."""
    if ticker in cache:
        return
    try:
        known = await source.validate_ticker(ticker)
    except (BadResponse, HTTPError) as exc:           # massive.exceptions, urllib3.exceptions
        logger.warning("market data failure for %s: %s", ticker, exc)
        raise AppError("market_unavailable", "market data provider unavailable") from exc
    if not known:
        raise AppError("unknown_ticker", f"no market data for {ticker}")
```

### Portfolio valuation
```python
# Source: prior-impl portfolio.py:23-54, renamed to the REQUIREMENTS field names
def get_portfolio(db, cache) -> dict:
    rows = db.query("SELECT ticker, quantity, avg_cost FROM positions WHERE user_id = ? ORDER BY ticker", (DEFAULT_USER,))
    positions = [value_position(r, cache) for r in rows]
    cash = db.query_one("SELECT cash_balance FROM users_profile WHERE id = ?", (DEFAULT_USER,))[0]
    return {
        "cash_balance": round(cash, 2),
        "total_value": round(cash + sum(p["market_value"] for p in positions), 2),
        "unrealized_pnl": round(sum(p["unrealized_pnl"] for p in positions), 2),
        "positions": positions,
    }

def value_position(row, cache) -> dict:
    price = cache.get_price(row["ticker"]) or row["avg_cost"]      # fallback: see Open Question 2
    cost, value = row["quantity"] * row["avg_cost"], row["quantity"] * price
    return {"ticker": row["ticker"], "quantity": row["quantity"], "avg_cost": row["avg_cost"],
            "current_price": price, "market_value": value,
            "unrealized_pnl": value - cost, "pct_change": (price - row["avg_cost"]) / row["avg_cost"]}
```
Rounding is a presentation choice; keep unrounded inside the sums and round only the returned numbers (the `total_value` line above sums unrounded `market_value`).

### History and snapshots
```python
def get_history(db) -> list[dict]:
    since = (datetime.now(UTC) - timedelta(hours=24)).isoformat()
    rows = db.query("SELECT total_value, recorded_at FROM portfolio_snapshots "
                    "WHERE user_id = ? AND recorded_at >= ? ORDER BY recorded_at", (DEFAULT_USER, since))
    return [dict(r) for r in rows]

async def snapshot_loop(db, cache, interval: float) -> None:
    while True:
        try:
            await record_snapshot(db, cache)
        except Exception:
            logger.exception("snapshot failed")
        await asyncio.sleep(interval)
```
`recorded_at` comes from `now()` = `datetime.now(UTC).isoformat()` [VERIFIED: database.py:15-17]. `isoformat()` omits the microseconds when they are zero, but lexicographic order still equals chronological order because `'+'` sorts before `'.'` [VERIFIED: probe: `2026-01-01T12:00:00+00:00 < 2026-01-01T12:00:00.000500+00:00` -> `True`], so the string comparison in the 24 h filter and `ORDER BY` is correct.

### Frozen source for deterministic API tests
```python
# tests/conftest.py or tests/api/conftest.py
class FrozenSource(MarketDataSource):
    """Writes fixed prices once and never ticks; unknown tickers are priced on validate."""
    def __init__(self, cache, prices): self._cache, self._prices, self._tickers = cache, prices, []
    async def start(self, tickers):
        for t in tickers: await self.add_ticker(t)
    async def stop(self): pass
    async def add_ticker(self, t):
        if t not in self._tickers: self._tickers.append(t)
        self._cache.update(t, self._prices.get(t, 100.0), baseline=self._prices.get(t, 100.0))
    async def remove_ticker(self, t):
        if t in self._tickers: self._tickers.remove(t)
        self._cache.remove(t)
    def get_tickers(self): return list(self._tickers)
    async def validate_ticker(self, t):
        if t not in self._cache: await self.add_ticker(t)
        return True
```
Inject with `monkeypatch.setattr("app.main.create_market_data_source", lambda cache: FrozenSource(cache, {"AAPL": 100.0}))` (the same seam Phase 1's failure test uses [VERIFIED: test_health.py:73]), then move prices with `client.app.state.cache.update("AAPL", 90.0)`.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Single shared connection, reads inside `write()` see in-flight state | Separate WAL reader; in-block reads via `conn` | Phase 1 WR-02 fix | The Phase 2 rule above; prior-impl predates it |
| `loop.create_task(...)` then `cancel()` | Cancel then `await` in the lifespan `finally` | n/a | Clean FOUND-05 |

**Deprecated/outdated:** `@app.on_event("startup"/"shutdown")` (use lifespan, already in place). CONCERNS.md "Reads are outside the write lock" item (superseded by the two-connection design).

## Runtime State Inventory

Not a rename/refactor/migration phase. Omitted. Note: an existing `db/finally.db` from earlier runs would keep the old schema (`IF NOT EXISTS`); this phase adds no schema change, so there is no migration concern.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Response field names follow REQUIREMENTS (`cash_balance`, `unrealized_pnl`, per-position `pct_change`, extra `market_value`), and `pct_change` is a **fraction** (`0.05` = 5%) because PORT-02 gives `(current_price - avg_cost) / avg_cost` with no x100. The untracked prior frontend `frontend/lib/types.ts` uses `cash`, `pnl_percent` (percent) and `market_value` [VERIFIED: frontend/lib/types.ts:10-25], so Phase 5 must adapt. `[ASSUMED]` that the user wants the literal requirement | Code Examples, PORT-01/02 | Hidden test or Phase 5 mismatch; cheap to flip now, expensive later. Confirm with the user |
| A2 | Valuation falls back to `avg_cost` when a held ticker has no cached price (e.g. Massive first poll failed) so the endpoint never errors | Code Examples | A position shows P&L 0 instead of an error; alternative is omitting or 502 |
| A3 | Snapshot loop records immediately at startup, then every 30 s (prior behaviour) rather than sleep-first | Pattern 1 | One extra row per restart; sleep-first gives deterministic test counts but an empty P&L chart for 30 s |
| A4 | Non-contract codes `not_found` / `method_not_allowed` / `http_error` for default 404/405 bodies | Pattern 2 | Frontend must handle unknown codes; purely additive |
| A5 | Trade success status is 200 and the body is `{id, ticker, side, quantity, price, executed_at}` (spec says only "returns the executed trade") | Code Examples | Frontend/chat shape mismatch; low cost to adjust |
| A6 | `GET /api/portfolio/history` returns a bare JSON list of `{total_value, recorded_at}` (PORT-03 says "as ... items"; the prior frontend type `Snapshot` matches) | PORT-03 | A wrapped object would break the prior-style client |
| A7 | One snapshot write after the trade commit (separate transaction) satisfies SNAP-02; TRADE-08 covers only cash/position/trade | Pattern 4 | If the snapshot must be atomic with the trade, move the insert into the block (valuation via `conn`) |

## Open Questions

1. **`pct_change` fraction vs percent, `cash_balance` vs `cash` (A1).**
   - What we know: REQUIREMENTS text says fraction and `cash_balance`; the old frontend used percent and `cash`; Phase 5 is not built yet.
   - Recommendation: follow REQUIREMENTS literally, note it in the plan, and have Phase 5 consume it. Confirm in plan review.
2. **Valuation when a held ticker has no price (A2).**
   - Recommendation: fall back to `avg_cost`, log nothing; Phase 3 keeps held tickers tracked so this is only a startup edge on Massive.
3. **Trades hitting Massive rate limits.** An uncached ticker costs one API call; on the free tier 5 calls/min minus 4 for polling leaves 1. A 429 becomes 502 `market_unavailable` after urllib3 retries (which can take a few seconds in a worker thread). Accepted; no extra throttling in Phase 2.
4. **Schema CHECK constraints (Phase 1 IN-04).** Optional (`quantity > 0`, `side IN ('buy','sell')`); `CREATE TABLE IF NOT EXISTS` will not alter existing files. Recommend skipping; service validation is sufficient.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| uv | all commands | yes | ran `uv run` this session | - |
| Python | backend | yes | 3.12.14 (`uv run --extra dev python --version`) | - |
| pytest + pytest-asyncio | tests | yes | 9.0.2 / 1.3.0 | - |
| ruff | lint gate | yes | 0.15.0 | - |
| Massive API key / network | Massive-path behaviour | no | - | Not needed: simulator default; Massive paths tested with stubbed `validate_ticker` |

**Missing dependencies with no fallback:** none.
**Missing dependencies with fallback:** live Massive access (use stubs; live verification is out of scope here).

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2 + pytest-asyncio 1.3.0 (`asyncio_mode = "auto"`), Starlette `TestClient` |
| Config file | `backend/pyproject.toml` `[tool.pytest.ini_options]` |
| Quick run command | `cd backend && uv run --extra dev pytest tests/services tests/api tests/db -q` |
| Full suite command | `cd backend && uv run --extra dev pytest -q && uv run --extra dev ruff check app/ tests/` |
| Baseline | 212 passed (run this session, 5.4 s) |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| TRADE-01/06 | buy 10 @100, buy 10 @120: cash 7800.0, qty 20, avg 110.0 | unit | `pytest tests/services/test_portfolio.py -k weighted` | Wave 0 |
| TRADE-06/07 | partial sell 5 @90 keeps avg 110.0, cash 8250.0; sell rest deletes row | unit | `pytest tests/services/test_portfolio.py -k sell` | Wave 0 |
| PORT-02 | after sell at 90: unrealized_pnl -300.0, pct_change -0.181818, total_value 9600.0 | unit | `pytest tests/services/test_portfolio.py -k loss` | Wave 0 |
| TRADE-04/05/08 | oversell, no position, insufficient cash: error code, and cash/positions/trades unchanged | unit | `pytest tests/services/test_portfolio.py -k reject` | Wave 0 |
| TRADE-02/03 | ` aapl ` -> AAPL; `AB1`, `TOOLONG`, `ß`, empty -> invalid_ticker; 0, -1, NaN, inf, 0.00001 -> invalid_quantity; 1.23456 -> 1.2346 | unit | `pytest tests/services/test_tickers.py` | Wave 0 |
| TRADE-09/API-02 | off-watchlist ticker trades; `validate_ticker` False -> 404; `BadResponse` and `MaxRetryError` -> 502 | api | `pytest tests/api/test_portfolio_api.py -k unknown or market` | Wave 0 |
| TRADE-10 | the route calls the same `execute_trade` object the chat will import | unit | assert route module references `services.portfolio.execute_trade` | Wave 0 |
| API-01 | 400/404/405/422 bodies all have `error` and `detail` | api | `pytest tests/api/test_errors.py` | Wave 0 |
| PORT-01 | response shape and field names; empty portfolio = 10000.0 | api | `pytest tests/api/test_portfolio_api.py -k portfolio` | Wave 0 |
| PORT-03/SNAP-02 | history oldest first, within 24 h (insert a 25 h old row, assert excluded), +1 row after a trade | api | `pytest tests/api/test_portfolio_api.py -k history` | Wave 0 |
| SNAP-01 | loop with `interval=0.01` writes several rows; failure inside the loop does not stop it | unit | `pytest tests/services/test_snapshots.py` | Wave 0 |
| FOUND-05 | after `TestClient` exit the snapshot task is `cancelled()`, source stopped, DB closed; failed `source.start` still closes the DB | api | `pytest tests/api -k shutdown` | Wave 0 |

Hand-calculated fixture (use `pytest.approx`): start cash 10000.0; buy 10 AAPL at 100 -> cash 9000, position 10 @ 100; price 120, buy 10 -> cash 7800, qty 20, avg (1000+1200)/20 = 110; price 90, sell 5 -> cash +450 = 8250, qty 15, avg 110; unrealized P&L (90-110) x 15 = -300; pct_change -20/110 = -0.181818; total value 8250 + 15 x 90 = 9600 (= 10000 - 100 realized loss - 300 unrealized).

### Sampling Rate
- **Per task commit:** `cd backend && uv run --extra dev pytest tests/services tests/api tests/db -q`
- **Per wave merge:** `cd backend && uv run --extra dev pytest -q && uv run --extra dev ruff check app/ tests/`
- **Phase gate:** full suite and ruff green, plus a live `uv run uvicorn app.main:app --port 8000` smoke (buy via curl, `GET /api/portfolio`, `GET /api/portfolio/history`, Ctrl+C exits with "Application shutdown complete" and no traceback).

### Wave 0 Gaps
- [ ] `tests/services/test_portfolio.py`, `test_tickers.py`, `test_snapshots.py` (new; folder exists empty)
- [ ] `tests/api/test_portfolio_api.py`, `test_errors.py` (new)
- [ ] `FrozenSource` helper in `tests/api/conftest.py` (or `tests/conftest.py`)
- [ ] **Rewrite or delete `test_exactly_one_api_route`** in `tests/api/test_health.py:53-56`: it asserts `paths == ["/api/health"]` and fails as soon as the portfolio router is included (Phase 1 IN-06 predicted this [VERIFIED: 01-VERIFICATION.md:142])
- Framework install: none

## Security Domain

`security_enforcement` is enabled, ASVS level 1 (`.planning/config.json`: `"security_enforcement": true`, `"security_asvs_level": 1`, `"security_block_on": "high"`).

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Single-user, no login by design (PLAN.md); keep the port bound locally |
| V3 Session Management | no | No sessions |
| V4 Access Control | no (by design) | Unauthenticated API; documented in CONCERNS.md |
| V5 Input Validation | yes | Pydantic body model, `normalize_ticker`/`normalize_quantity`, `side` allow-list |
| V6 Cryptography | no | None used |
| V8/V9 Data and error handling | yes | Contract error bodies; generic `market_unavailable` text, no upstream body echoed |

### Known Threat Patterns

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| SQL injection via ticker | Tampering | Parameterised `?` placeholders only; ticker also restricted to `[A-Za-z.\-]{1,5}` |
| NaN / inf / overflow quantity corrupting cash | Tampering | `math.isfinite` guard after rounding (Pitfall 4); `inf * price` can never pass the cash check |
| Unicode case-folding bypass of the ticker rule | Tampering | ASCII-range regex before `upper()` (Pitfall 5) |
| Double-spend by concurrent trades | Tampering | One write lock; cash and position read through `conn` inside the transaction |
| Upstream failure detail leakage (Massive body / URL) | Information disclosure | Generic detail, log server-side only |
| Arbitrary ticker trades exhausting the Massive free-tier budget | Denial of service | Accepted risk, single local user; 502 on rate limit; documented |
| Unhandled 500 with traceback to client | Information disclosure | Uvicorn returns a bare 500 body without a traceback; optional catch-all handler |

## Sources

### Primary (HIGH confidence)
- Repository files read this session: `backend/app/db/database.py`, `schema.sql`, `main.py`, `config.py`, `services/tracking.py`, `routes/health.py`, `market/interface.py`, `cache.py`, `models.py`, `massive_client.py`, `simulator.py`, `factory.py`; `backend/tests/conftest.py`, `tests/api/conftest.py`, `tests/api/test_health.py`, `tests/db/test_database.py`; `backend/pyproject.toml`, `uv.lock`; `prior-impl/backend/app/{errors,main}.py`, `services/{portfolio,snapshots,tickers,pricing,tracking}.py`, `routes/portfolio.py`, `tests/api/test_api.py`; `.planning/{REQUIREMENTS,STATE,ROADMAP}.md`, `.planning/codebase/CONCERNS.md`, Phase 1 `01-RESEARCH/PATTERNS/REVIEW/REVIEW-DISPOSITION/VERIFICATION/SECURITY` and `01-03-SUMMARY`; `planning/PLAN.md` (via CLAUDE.md); `frontend/lib/types.ts`.
- Probes run in `backend/` with `uv run` this session: stale read inside `write()`; NaN acceptance (pydantic float, round, `<= 0`, SQLite NOT NULL); `ß.upper()`; urllib3 `MaxRetryError` subclassing `HTTPError`; Massive client exception types for 429/401/403/404/refused against a local HTTP server; FastAPI default 404/405 bodies and custom handlers; pytest duplicate-basename collection error; ISO timestamp ordering; baseline `pytest -q` (212 passed).
- `massive/exceptions.py` and `massive/rest/base.py` (installed package source) for `BadResponse` and the retry `status_forcelist`.

### Secondary (MEDIUM confidence)
- None used; no external web sources were needed (all behaviour proven locally).

### Tertiary (LOW confidence)
- None.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, no new libraries; versions read from the lock.
- Architecture: HIGH, direct extension of the Phase 1 structure and a working prior implementation.
- Pitfalls: HIGH, each one reproduced by a probe or read from source this session.
- Response field naming (A1): MEDIUM, a requirement-versus-legacy-frontend ambiguity needing user confirmation.

**Research date:** 2026-11-18
**Valid until:** 30 days (stable stack; the locked dependency set does not change in this phase)
