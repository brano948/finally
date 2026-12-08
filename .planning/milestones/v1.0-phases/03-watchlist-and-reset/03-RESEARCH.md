# Phase 3: Watchlist and Reset - Research

**Researched:** 2026-11-19
**Domain:** FastAPI service and route layer over SQLite (stdlib sqlite3) plus the existing market-data source and price cache
**Confidence:** HIGH for the design (all pieces already exist or are fully specified in the Phase 2 plans); MEDIUM only where a Phase 2 symbol is not yet in code

## Summary

Phase 3 adds no new technology and no new packages. It is a thin service and route layer on top of three things that already exist (database module with `write()`, `seed_watchlist()`, `wanted_tickers`, the market `MarketDataSource` contract) and four things that Phase 2 is planned to create but has NOT yet built (`AppError` and handlers, `normalize_ticker`, `ensure_price`, `sync_tracked`, the `FrozenSource` test fixture). Phase 3 must be planned against the Phase 2 plans as the contract. If Phase 2 changes a signature during execution, Phase 3 plans must be re-checked against the executed code.

The central design is the same as the Phase 2 trade path: validate and normalise before the lock; do any awaiting (price lookup) before the lock; inside `async with db.write() as conn:` read ONLY through `conn`, do every read before the writes, and never await; after the block (in a `finally`) call `sync_tracked(db, source)` so the market source always matches watchlist-union-positions. That one re-sync is what produces WATCH-05 (removed ticker with a position keeps streaming), WATCH-06 (removed ticker with no position leaves the cache), WATCH-02 (added ticker starts streaming) and RESET-02 (tracking matches the defaults after reset). No tracking logic is written in Phase 3.

Reset is one `write()` block: delete from positions, trades, portfolio_snapshots, chat_messages and watchlist; set cash to `STARTING_CASH`; call `db.seed_watchlist()`; commit; then `sync_tracked`. The write lock already serialises it with the snapshot loop, so no mixed state is possible. I proved the reset sequence, the duplicate-insert rollback, the `rowcount` behaviour and the stale in-block reader against a real temporary database this session (see Code Examples and Pitfalls).

**Primary recommendation:** Put `list_watchlist`, `add_ticker`, `remove_ticker` in `backend/app/services/watchlist.py` and `reset_portfolio` in `backend/app/services/reset.py`; each takes `(db, cache, source, ...)` and is the single function the route and (in Phase 6) chat both call. Do the duplicate / not-in-list check as a `conn` read inside `db.write()`, never through `db.query`.

## Project Constraints (from CLAUDE.md)

- Use `uv` only: `uv run ...`, `uv add ...`; never `python3` or `pip install`. [VERIFIED: C:\Users\A47750693\.claude\CLAUDE.md in session context]
- Keep it simple, work in small increments, do not over-engineer or program defensively; exception handling only where needed.
- Identify root cause with evidence before fixing.
- Short modules, short functions, clear names; docstrings over inline comments.
- No emojis in code, prints or logging. Keep README concise.
- Use latest library APIs.
- PLAN.md contract: error body `{"error": "<code>", "detail": "..."}`; validation errors 400, unknown ticker 404; manual API and LLM paths share one service function each; all writes go through the single write lock; each multi-step write is one transaction; single uvicorn worker (price cache is in memory).
- Do not modify `backend/app/market/` (completed and validated component).
- Do not commit (instruction from the invoking agent).

<user_constraints>
## User Constraints (from CONTEXT.md)

No CONTEXT.md exists for Phase 3 (no `/gsd-discuss-phase` was run). There are no locked decisions, no discretion list and no deferred ideas from the user. The binding constraints are the requirements below, `planning/PLAN.md`, the STATE.md decisions (for example the extended error codes `invalid_request`, `market_unavailable` 502, `chat_unavailable` 503) and the project constraints above.

### Locked Decisions
None recorded.

### Claude's Discretion
All implementation choices (module names, response field names beyond PLAN.md, whether reset records a snapshot) are open; recommendations are given and logged in the Assumptions Log.

### Deferred Ideas (OUT OF SCOPE)
- HIST-01 (prune snapshots older than 24 h) is deferred to v2 per STATE.md.
- Frontend watchlist UI (Phase 5) and the chat integration itself (Phase 6) are out of scope; Phase 3 only guarantees the service functions and the chat-history clearing that those phases reuse.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| WATCH-01 | `GET /api/watchlist` returns tickers with latest price and daily change % | `list_watchlist` reads `watchlist` via `db.query` and joins to `cache.get(ticker)` (`PriceUpdate.to_dict()` fields); price is null if not cached (Massive before first poll) |
| WATCH-02 | `POST /api/watchlist {ticker}` validates (TRADE-02 rules, Massive lookup per TRADE-09) and adds | `normalize_ticker` then `ensure_price` before the lock; insert inside `write()`; `sync_tracked` after |
| WATCH-03 | Duplicate add returns 400 `duplicate_watchlist` | `conn` existence check inside `write()`; raise `AppError("duplicate_watchlist", ...)`; STATUS map gives 400 |
| WATCH-04 | `DELETE /api/watchlist/{ticker}` removes; absent ticker returns 400 `not_in_watchlist` | `DELETE ... ` then check `cursor.rowcount == 0` (proven) or pre-check through `conn` |
| WATCH-05 | Removed ticker with open position keeps position and price | `sync_tracked` wanted set = watchlist UNION positions (`wanted_tickers`), so the ticker stays tracked; no position rows touched |
| WATCH-06 | Removed ticker with no position stops tracking; price leaves cache | `sync_tracked` calls `source.remove_ticker`, which drops it from the cache (market contract) |
| WATCH-07 | REST and LLM watchlist changes call the same service function | Route handler only calls `services.watchlist.add_ticker` / `remove_ticker`; test asserts the route module references them |
| RESET-01 | Reset sets cash to 10000.0 and deletes positions, trades, snapshots | `reset_portfolio` in one `write()` block |
| RESET-02 | Reset restores ten default tickers (removing others) and updates tracking | DELETE watchlist, `db.seed_watchlist()`, then `sync_tracked` |
| CHAT-08 | Reset clears chat history | `DELETE FROM chat_messages` in the same transaction; Phase 6 needs no extra work |
</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Watchlist add/remove business rules (duplicate, not-in-list, ticker validity) | API / Backend service | Database / Storage (UNIQUE constraint as backstop) | One service function shared by REST and chat; browser never owns rules |
| Latest price and daily change % for the watchlist | API / Backend (reads PriceCache) | Database (ticker list) | Price cache is in-process memory; DB only holds the ticker names |
| Price tracking set (watchlist union positions) | API / Backend (`sync_tracked` over MarketDataSource) | — | Source lifecycle is a backend concern; DB is the source of truth for the wanted set |
| Portfolio reset (atomic multi-table clear and reseed) | Database / Storage (single transaction) | API / Backend (lock, orchestration, re-sync) | Atomicity is a transaction property; lock serialises with the snapshot loop |
| Error contract and HTTP status mapping | API / Backend (`errors.py` handlers) | — | Shared by every route |
| Watchlist UI, confirmation of reset | Browser / Client (Phase 5) | — | Out of scope here |

## Phase 2 Symbols Phase 3 Depends On

Phase 2 is planned (commit 37dd338) but NOT executed. As of this session none of these exist in code; the plan text is the source of truth. [VERIFIED: 02-01-PLAN.md:322-346]

| Symbol | Planned location | Planned signature / behaviour | Phase 3 use |
|--------|------------------|-------------------------------|-------------|
| `AppError(code, detail)` | `backend/app/errors.py` | "an Exception with code and detail attributes" | raise `duplicate_watchlist`, `not_in_watchlist` |
| `STATUS` map | `errors.py` | "400 for invalid_ticker, invalid_quantity, invalid_request, insufficient_cash, insufficient_shares, duplicate_watchlist and not_in_watchlist; 404 for unknown_ticker; 502 for market_unavailable; 503 for chat_unavailable" | no change needed; both new codes already map to 400 |
| `register_handlers(app)` | `errors.py`, called in `create_app` | AppError, RequestValidationError (400 `invalid_request`), StarletteHTTPException (404 `not_found`, 405 `method_not_allowed`, else `http_error`) | no change; watchlist router just raises |
| `normalize_ticker(raw)` | `backend/app/services/tickers.py` | "strips it, applies fullmatch to the stripped string before any upper-casing, and returns the upper-cased string"; raises `invalid_ticker` | call at top of add and remove |
| `ensure_price(ticker, cache, source)` | `backend/app/services/pricing.py` | returns at once if cached; else awaits `source.validate_ticker`; `unknown_ticker` if False; `market_unavailable` (generic detail) on Massive `BadResponse` / urllib3 `HTTPError` | call in `add_ticker` BEFORE the lock. Note the argument order is `(ticker, cache, source)` per the plan text; re-check against executed code |
| `sync_tracked(db, source)` | `backend/app/services/tracking.py` | async; wanted = `wanted_tickers(db)`; tracked = `set(source.get_tickers())`; add `sorted(wanted - tracked)`, remove `sorted(tracked - wanted)` | call after every watchlist write and after reset |
| `FrozenSource`, `make_source` | `backend/tests/conftest.py` | fixed-price source; `add_ticker` seeds only if the ticker has no cached price (default 100.0); `remove_ticker` calls `cache.remove`; `validate_ticker` returns True | all Phase 3 tests |
| `frozen_client` | `backend/tests/api/conftest.py` | TestClient with FrozenSource, snapshot interval 3600, waits for the startup snapshot row; exposes `app.state.source` / `.db` / `.cache` | API tests |
| `app.state.db / .cache / .source` | `main.py` lifespan | used by Phase 2 route: `request.app.state.db`, `.cache`, `.source` | watchlist and reset routes read the same |
| Single write lock | `Database.write()` | exists today [VERIFIED below] | unchanged |
| `routes/portfolio.py` router, prefix `/api/portfolio` | Phase 2 | Phase 3 adds `POST /reset` here | |
| `test_exactly_one_api_route` rewrite | Phase 2 | Phase 2 replaces the assertion that `paths == ["/api/health"]` | Phase 3 must not reintroduce a fixed route list |

**Existing code verified this session** (read in full before compaction; key lines re-confirmed by grep after):

- `Database.write()` [VERIFIED: backend/app/db/database.py:89-91 plus read of the block]:
  ```python
  @asynccontextmanager
  async def write(self):
      """Serialise writers and run the block in one transaction."""
      async with self._lock:
          self.conn.execute("BEGIN")
          try:
              yield self.conn
              self.conn.execute("COMMIT")
          except BaseException:
              self.rollback()
              raise
  ```
- `seed_watchlist` [VERIFIED: backend/app/db/database.py:73-78]:
  ```python
  def seed_watchlist(self) -> None:
      """Insert the default tickers (caller owns the transaction)."""
      self.conn.executemany(
          "INSERT INTO watchlist (id, user_id, ticker, added_at) VALUES (?, ?, ?, ?)",
          [(new_id(), DEFAULT_USER, t, now()) for t in DEFAULT_TICKERS],
      )
  ```
- `now()` line 15 and `new_id()` line 20, `query` line 80 and `query_one` line 84 (reader connection), `_lock` line 39, `rollback` line 68 [VERIFIED: grep of database.py].
- Constants [VERIFIED: backend/app/config.py:11-13]: `DEFAULT_USER = "default"`, `DEFAULT_TICKERS = ["AAPL", "GOOGL", "MSFT", "AMZN", "TSLA", "NVDA", "META", "JPM", "V", "NFLX"]`, `STARTING_CASH = 10000.0`.
- `wanted_tickers(db)` exists in `backend/app/services/tracking.py` as `SELECT ticker FROM watchlist WHERE user_id = ? UNION SELECT ticker FROM positions WHERE user_id = ?` [VERIFIED: read before compaction]. It reads through `db.query` (the reader), so it sees committed data only.

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| FastAPI | 0.128.7 | routes, `Request`, `APIRouter` | already the project web layer [VERIFIED: backend lockfile read in Phase 1/2 research] |
| pydantic | 2.12.5 | request models (`{ticker}` body) | already in use |
| sqlite3 (stdlib) | Python 3.12.14 | two-connection WAL access | already in use; Python version confirmed by `uv run python --version` this session |
| pytest / pytest-asyncio | 9.0.2 / 1.3.0 (auto mode) | tests | already configured |
| ruff | 0.15.0 | lint | already configured |

### Supporting
None. No new packages.

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Hand-written SQL via `conn.execute` | SQLAlchemy / ORM | rejected: project is deliberately stdlib sqlite3 |
| `INSERT OR IGNORE` + rowcount for duplicates | plain INSERT + catch `sqlite3.IntegrityError` | both work (proven); a `conn` pre-check read inside the lock is clearest and avoids exception-driven flow |

**Installation:** none.

**Version verification:** No packages are added, so no registry lookup is required. Versions above are the already-locked ones recorded in the Phase 1 and 2 research; `uv run python --version` returned `Python 3.12.14` this session.

## Package Legitimacy Audit

No external packages are installed in this phase. Packages removed due to SLOP: none. Packages flagged SUS: none. The Package Legitimacy Gate was therefore not run (nothing to check).

## Architecture Patterns

### System Architecture Diagram

```
HTTP client / (Phase 6) chat executor
        |
        v
POST /api/watchlist {ticker}        DELETE /api/watchlist/{ticker}      POST /api/portfolio/reset
        |                                   |                                    |
        v                                   v                                    v
routes/watchlist.py (thin)          routes/watchlist.py (thin)           routes/portfolio.py (thin)
        |                                   |                                    |
        v                                   v                                    v
services.watchlist.add_ticker       services.watchlist.remove_ticker      services.reset.reset_portfolio
  1 normalize_ticker (raises invalid_ticker)                                     |
  2 ensure_price (unknown_ticker / market_unavailable)  [outside lock]           |
        |                                   |                                    |
        +-----------------+-----------------+------------------------------------+
                          v
              async with db.write() as conn      (single asyncio.Lock + BEGIN/COMMIT)
                add/remove:  read via conn -> duplicate / not_in_watchlist -> INSERT or DELETE
                reset:       DELETE positions, trades, snapshots, chat_messages, watchlist
                             UPDATE cash = STARTING_CASH ; db.seed_watchlist()
                          |   (commit, or rollback on any exception)
                          v
              finally: await sync_tracked(db, source)
                          wanted = watchlist UNION positions   (reads committed data)
                          source.add_ticker for new ; source.remove_ticker (drops from cache) for gone
                          |
                          v
              PriceCache  <---- background simulator / Massive poller
                          |
                          v
GET /api/watchlist: db.query(watchlist) + cache.get(ticker).to_dict() fields -> JSON
```

### Recommended Project Structure
```
backend/app/
├── services/
│   ├── watchlist.py      # NEW: list_watchlist, add_ticker, remove_ticker
│   └── reset.py          # NEW: reset_portfolio
├── routes/
│   ├── watchlist.py      # NEW: GET/POST/DELETE /api/watchlist
│   └── portfolio.py      # EDIT (Phase 2 file): add POST /reset
└── main.py               # EDIT: include watchlist router
backend/tests/
├── services/test_watchlist.py, test_reset.py       # unique basenames
└── api/test_watchlist_api.py, test_reset_api.py    # unique basenames
```
Rationale for `services/reset.py`: keeps `services/portfolio.py` (already the largest Phase 2 module) short, matching the "short modules" rule. Placing it in `services/portfolio.py` instead is also acceptable (the prior implementation did so); this is a discretion call.

### Pattern 1: Shared service function, thin route
**What:** The route body only extracts `request.app.state.{db,cache,source}` and calls the service. Chat (Phase 6) imports the same function. Same pattern as `execute_trade` in `routes/portfolio.py` [VERIFIED: 02-01-PLAN.md:342].
**When to use:** every mutation.

### Pattern 2: Validate and await before the lock, read through `conn` inside, re-sync after commit
**Example (skeleton; names for Phase 2 symbols follow the Phase 2 plan text):**
```python
# backend/app/services/watchlist.py
from app.config import DEFAULT_USER
from app.db.database import new_id, now
from app.errors import AppError
from app.services.pricing import ensure_price
from app.services.tickers import normalize_ticker
from app.services.tracking import sync_tracked


def list_watchlist(db, cache) -> list[dict]:
    """Watchlist tickers in a stable order with latest price and daily change."""
    rows = db.query(
        "SELECT ticker FROM watchlist WHERE user_id = ? ORDER BY added_at, ticker",
        (DEFAULT_USER,),
    )
    return [_entry(r["ticker"], cache.get(r["ticker"])) for r in rows]


def _entry(ticker: str, update) -> dict:
    if update is None:  # Massive: no price until the first poll after add
        return {"ticker": ticker, "price": None, "previous_price": None,
                "daily_change_percent": None, "direction": None, "timestamp": None}
    d = update.to_dict()
    keys = ("price", "previous_price", "daily_change_percent", "direction", "timestamp")
    return {"ticker": ticker, **{k: d[k] for k in keys}}


async def add_ticker(db, cache, source, raw: str) -> dict:
    """Add a ticker to the watchlist (shared by REST and chat)."""
    ticker = normalize_ticker(raw)
    await ensure_price(ticker, cache, source)  # may await; never inside the lock
    try:
        async with db.write() as conn:
            if _on_list(conn, ticker):
                raise AppError("duplicate_watchlist", f"{ticker} is already on the watchlist")
            conn.execute(
                "INSERT INTO watchlist (id, user_id, ticker, added_at) VALUES (?, ?, ?, ?)",
                (new_id(), DEFAULT_USER, ticker, now()),
            )
    finally:
        await sync_tracked(db, source)  # after commit or rollback
    return {"ticker": ticker}


async def remove_ticker(db, cache, source, raw: str) -> dict:
    """Remove a ticker; a held position keeps its price (sync_tracked uses the union)."""
    ticker = normalize_ticker(raw)
    try:
        async with db.write() as conn:
            if not _on_list(conn, ticker):
                raise AppError("not_in_watchlist", f"{ticker} is not on the watchlist")
            conn.execute("DELETE FROM watchlist WHERE user_id = ? AND ticker = ?",
                         (DEFAULT_USER, ticker))
    finally:
        await sync_tracked(db, source)
    return {"ticker": ticker}


def _on_list(conn, ticker: str) -> bool:
    row = conn.execute("SELECT 1 FROM watchlist WHERE user_id = ? AND ticker = ?",
                       (DEFAULT_USER, ticker)).fetchone()
    return row is not None
```
Notes on the skeleton:
- `PriceUpdate.to_dict()` keys [VERIFIED: backend/app/market/models.py:54-62]: `"ticker"`, `"price"`, `"previous_price"`, `"baseline"`, `"timestamp"`, `"change"`, `"change_percent"`, `"daily_change_percent"`, `"direction"`. Note `change_percent` is the tick-over-tick change; the daily change % (WATCH-01) is `daily_change_percent` (relative to baseline). The skeleton maps `daily_change_percent` to the response field `change_percent`; to avoid confusion with the tick-level key, prefer returning it under the name `daily_change_percent` unchanged (A2).
- The remove path needs no `cache` argument, but keeping `(db, cache, source, raw)` for both mutators gives chat one uniform call shape. Discretion.
- The `finally` re-sync after a failed add is required: `ensure_price` calls `source.validate_ticker`, which on the simulator adds the ticker to the source (and cache) as a side effect. If the insert then fails as a duplicate that is harmless, but if a later step fails the ticker would stay tracked; `sync_tracked` untracks anything not wanted (this is the same finally re-sync used in `execute_trade`, 02-01-PLAN.md:330).

### Pattern 3: Reset in one transaction
```python
# backend/app/services/reset.py
from app.config import DEFAULT_USER, STARTING_CASH
from app.services.tracking import sync_tracked

CLEARED = ("positions", "trades", "portfolio_snapshots", "chat_messages", "watchlist")


async def reset_portfolio(db, source) -> dict:
    """Return the account to its starting state (RESET-01, RESET-02, CHAT-08)."""
    try:
        async with db.write() as conn:
            for table in CLEARED:
                conn.execute(f"DELETE FROM {table} WHERE user_id = ?", (DEFAULT_USER,))
            conn.execute("UPDATE users_profile SET cash_balance = ? WHERE id = ?",
                         (STARTING_CASH, DEFAULT_USER))
            db.seed_watchlist()  # uses db.conn, the same connection write() yields
    finally:
        await sync_tracked(db, source)
    return {"cash_balance": STARTING_CASH}
```
`CLEARED` is a constant tuple of fixed table names (no user input), so the f-string is not an injection vector. Delete order is irrelevant for correctness (the schema has no foreign keys [VERIFIED: schema.sql read]), only for readability.

### Anti-Patterns to Avoid
- **Checking duplicates through `db.query` outside or inside the lock.** The reader does not see in-transaction rows and, outside the lock, another writer can interleave (check-then-act race). The prior implementation did this; do not port it.
- **`await` inside `db.write()`.** The lock is held for the whole await; with `sync_tracked` it can also reorder reads. Re-sync only after the block.
- **Calling `sync_tracked` inside the block.** It reads through `db.query` (reader) and would compute the wanted set from pre-transaction data, giving the wrong tracked set.
- **Re-deriving the tracked set by hand** in add/remove/reset. Always call `sync_tracked`.
- **Truncating or recreating tables on reset.** Use DELETE inside the transaction so rollback is possible; do not call `db.init()`.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Ticker validation / normalisation | A second regex in the watchlist module | `normalize_ticker` (Phase 2) | one TRADE-02 rule set; unicode bypass and strip-before-upper already handled |
| Price lookup for a new ticker and Massive error mapping | Direct `source.validate_ticker` calls | `ensure_price` (Phase 2) | already maps provider errors to `market_unavailable` with a generic detail |
| Keeping the market source in step with the DB | Per-endpoint add/remove of source tickers | `sync_tracked` | single definition of "watchlist union positions" |
| Default watchlist seeding | A second list of default tickers | `db.seed_watchlist()` and `DEFAULT_TICKERS` | already used by `init()`; reset and first launch cannot diverge |
| Error body and status mapping | Per-route `JSONResponse` | `AppError` plus `register_handlers` | one contract for all routes and for the chat flow |
| Write serialisation | A new lock | `db.write()` | PLAN.md requires one write lock |
| Test price control | Patching the simulator | `FrozenSource` / `make_source` | simulator rewrites prices every 500 ms |

**Key insight:** every hard part of this phase (locking, validation, tracking, seeding, errors) already has a single owner; Phase 3 is wiring plus correct ordering of the calls.

## Runtime State Inventory

Not applicable: this phase is not a rename, refactor or migration. It adds new functionality. Omitted per the template.

## Common Pitfalls

### Pitfall 1: Stale reads inside `write()`
**What goes wrong:** `db.query()` inside the block returns pre-transaction data. Proven this session: inside the reset block, after DELETE+seed, `db.query("SELECT 1 FROM watchlist")` returned 11 rows (the old state: 10 defaults plus ZZZ) while `conn.execute(...)` returned 10.
**Why:** `query` uses the separate `reader` connection on the WAL file, which sees only committed data.
**How to avoid:** inside the block use `conn.execute` only; put all reads before writes; run `sync_tracked` and any `db.query` after commit.
**Warning signs:** a duplicate or not-in-list check that passes when it should fail only under concurrency; a test that "works" only when run alone.

### Pitfall 2: Tracked set drifts after a failure
**What goes wrong:** `ensure_price` tracks a new ticker on the simulator (validate adds it). If the add then fails (duplicate, DB error), the ticker stays tracked and its price streams though it is on nobody's list.
**How to avoid:** `sync_tracked` in a `finally`. **Test:** make the insert raise (for example monkeypatch `new_id` in the watchlist module to raise) on an add of a new ticker, and assert the ticker is not in `source.get_tickers()`; mutation check: remove the `await sync_tracked` and see the test fail.

### Pitfall 3: Massive adds have no price yet
**What goes wrong:** Massive `add_ticker` only appends to the tracked list; the price appears after the next poll (up to 15 s on the free tier). `GET /api/watchlist` straight after a POST finds no cache entry. [VERIFIED: massive_client.py read before compaction; recorded in session summary]
**How to avoid:** `list_watchlist` must tolerate `cache.get(t) is None` and return `price: null`. `ensure_price` already calls `validate_ticker`, which for Massive fetches one snapshot; whether that populates the cache is unconfirmed (A5), so null tolerance is mandatory.

### Pitfall 4: Reset racing with the snapshot loop
**What goes wrong:** a 30-second snapshot could write a pre-reset total after the reset, or interleave.
**Why it does not happen:** both go through `db.write()` (one lock), so each runs fully before or after the other. A snapshot after reset is valid (valuation of the reset state, cash 10000 and no positions, equals 10000.0).
**Consequence for tests:** do not assert exactly zero snapshot rows in a test that can see a loop tick. `frozen_client` fixes the interval at 3600 s, so a count of zero after reset is safe there only if the startup snapshot is also deleted by reset (it is: reset deletes all snapshots). Prefer asserting the count before-vs-after and that no row has a pre-reset value.
**Recommendation (A3):** do NOT record a snapshot inside reset; RESET-01 says snapshots are deleted, and an immediate snapshot would contradict "deletes all snapshots". The loop produces the next one within 30 s.

### Pitfall 5: Ordering of ticker order in `GET /api/watchlist`
**What goes wrong:** `seed_watchlist()` gives all ten rows the same `added_at`. Proven this session: `distinct added_at: 1 of 10`. `ORDER BY added_at, ticker` therefore returns alphabetical order (`AAPL, AMZN, GOOGL, JPM, META, MSFT, NFLX, NVDA, TSLA, V`), while `ORDER BY rowid` returns the seed order (`AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX`).
**How to avoid:** pick one deliberately. Recommendation: `ORDER BY added_at, rowid`, so defaults appear in the PLAN.md order and later additions follow in insertion order. Tests must not hard-code alphabetical order if this is chosen. (Discretion; A4.)

### Pitfall 6: Test file basename collisions
**What goes wrong:** no `__init__.py` under `tests/api`, `tests/db`, `tests/services`; pytest fails collection on duplicate basenames. [VERIFIED: 02-VALIDATION.md:67]
**How to avoid:** use `test_watchlist.py`, `test_reset.py` (services) and `test_watchlist_api.py`, `test_reset_api.py` (api); check against Phase 2 names (`test_portfolio.py`, `test_tickers.py`, `test_snapshots.py`, `test_portfolio_api.py`, `test_errors.py`).

### Pitfall 7: `FrozenSource.add_ticker` seeds only if missing
Phase 2 designed it this way so a re-sync does not overwrite prices a test has set [VERIFIED: 02-01-PLAN.md:346]. Consequence for WATCH-06 and RESET-02 tests: assert on `source.get_tickers()` and `cache.get(t) is None` (removed via `cache.remove`), not on price values after re-add.

### Pitfall 8: Existing "exactly one route" test
`tests/api/test_health.py::test_exactly_one_api_route` asserts `paths == ["/api/health"]`; Phase 2 rewrites it [VERIFIED: 02-VALIDATION.md:66]. If Phase 3 executes with that rewrite in place, nothing to do; if the rewrite pins an explicit route list, Phase 3 must extend it with `/api/watchlist`, `/api/watchlist/{ticker}`, `/api/portfolio/reset`.

### Pitfall 9: DELETE of a ticker path segment
`DELETE /api/watchlist/{ticker}` receives the raw path text. Tickers may contain `.` and `-` (valid per TRADE-02), which are legal in a path. Do not special-case; pass through `normalize_ticker`. Lower-case and padded input is normalised (a space would arrive percent-encoded; Starlette decodes it).

## Code Examples

### Route module
```python
# backend/app/routes/watchlist.py
from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.services import watchlist

router = APIRouter(prefix="/api/watchlist")


class AddRequest(BaseModel):
    ticker: str


@router.get("")
def get_watchlist(request: Request):
    return watchlist.list_watchlist(request.app.state.db, request.app.state.cache)


@router.post("")
async def post_watchlist(body: AddRequest, request: Request):
    s = request.app.state
    return await watchlist.add_ticker(s.db, s.cache, s.source, body.ticker)


@router.delete("/{ticker}")
async def delete_watchlist(ticker: str, request: Request):
    s = request.app.state
    return await watchlist.remove_ticker(s.db, s.cache, s.source, ticker)
```
`app.state.{db,cache,source}` are the attributes the Phase 2 route uses (02-01-PLAN.md:342). Note `GET ""` with `prefix="/api/watchlist"` yields `/api/watchlist` without a trailing-slash redirect.

Reset route (edit to `routes/portfolio.py`):
```python
@router.post("/reset")
async def reset(request: Request):
    s = request.app.state
    return await reset_portfolio(s.db, s.source)
```

### Proven database behaviour (temporary-database probe run this session)
```
distinct added_at: 1 of 10
order by added_at,ticker: ['AAPL', 'AMZN', 'GOOGL', 'JPM', 'META', 'MSFT', 'NFLX', 'NVDA', 'TSLA', 'V']
order by rowid         : ['AAPL', 'GOOGL', 'MSFT', 'AMZN', 'TSLA', 'NVDA', 'META', 'JPM', 'V', 'NFLX']
delete missing rowcount: 0
delete present rowcount: 1
insert-or-ignore dup rowcount: 0
insert-or-ignore new rowcount: 1
IntegrityError: UNIQUE constraint failed: watchlist.user_id, watchlist.ticker
cash after rollback: 10000.0
in-block db.query sees (stale): 11  conn sees: 10
after commit: True 10000.0 0
```
[VERIFIED: probe executed this session with `uv run python /tmp/probe3.py` in `backend/`; same sequence the reset service uses]. The final line shows that after the reset sequence the watchlist equals `DEFAULT_TICKERS` in seed order, cash is `10000.0` and chat rows are 0. A plain duplicate INSERT raises `sqlite3.IntegrityError` and `write()` rolls back the whole block, so the UNIQUE constraint is a correct backstop even if the `conn` pre-check were skipped.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Prior implementation: duplicate check via `db.query_one` outside the lock | Check through `conn` inside `db.write()` | Phase 2 design (A "read through conn" rule, STATE.md blocker note) | closes a check-then-act race |
| Prior reset inside `services/portfolio.py` | Separate small module | this phase | short modules |

**Deprecated/outdated:** the prior-impl code (gitignored `prior-impl/`) is a reference only; do not cite its paths in plans.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Phase 2 will land the symbols with the signatures in the plan text (notably `ensure_price(ticker, cache, source)` and `sync_tracked(db, source)`) | Phase 2 Symbols | Phase 3 plans fail to import or mis-order arguments; re-read executed code before planning/execution |
| A2 | Response shapes: GET returns a JSON list of `{ticker, price, previous_price, daily_change_percent, direction, timestamp}` (null price fields when uncached); POST returns `{ticker}` with 200; DELETE returns `{ticker}` with 200; reset returns `{cash_balance: 10000.0}`; `PriceUpdate.to_dict()` key names as listed | Pattern 2 | Phase 5 frontend and E2E tests built on a different shape. PLAN.md does not fix these shapes; confirm with `models.py` and decide once |
| A3 | Reset does not record a snapshot | Pitfall 4 | If the P&L chart needs a point right after reset, the frontend sees an empty chart for up to 30 s |
| A4 | List order is `ORDER BY added_at, rowid` | Pitfall 5 | Tests or UI expecting alphabetical order |
| A5 | Massive `validate_ticker` may or may not populate the cache, so a just-added ticker can have no price (null) until the next poll | Pitfall 3 | If it always populates, null handling is dead code (harmless); if the planner assumes it always populates, GET breaks under Massive |
| A6 | Reset is unauthenticated and destructive; accepted risk because the app is single-user, local and has no login by design | Security Domain | None for the stated scope; revisit only if exposed beyond localhost |
| A7 | POST status is 200 (not 201) and DELETE returns 200 with a body (not 204) | Code Examples | Client/E2E expectation mismatch; pick one and fix in the plan |
| A8 | Ticker-validation errors on DELETE (malformed ticker) return 400 `invalid_ticker`, same as add | Pitfall 9 | None; follows PLAN.md |

## Open Questions

1. **Should `GET /api/watchlist` also return tickers held only as positions?**
   - Known: PLAN.md says "Current watchlist tickers with latest prices"; held-only tickers are not on the watchlist.
   - Recommendation: no; watchlist rows only. The positions list is `GET /api/portfolio`.
2. **Should reset also clear in-memory price history or reset simulator prices?**
   - Known: PLAN.md and the requirements say only cash, positions, trades, snapshots, chat and watchlist.
   - Recommendation: no; prices are market state, not account state.
3. **Do any removed-but-held tickers disappear from the stream on reset?**
   - Known: after reset positions are deleted, so `sync_tracked` untracks every non-default ticker. This is the intended RESET-02 result.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python via uv | all backend work | yes | 3.12.14 (`uv run python --version`) | none needed |
| SQLite (stdlib) | database | yes | stdlib (probe ran) | none needed |
| pytest / ruff via `uv run --extra dev` | validation | yes (configured in Phase 1/2) | 9.0.2 / 0.15.0 | none needed |
| Massive API key / network | live Massive check | no (optional) | - | tests stub the source; live check manual-only |

No missing blocking dependencies.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2 + pytest-asyncio 1.3.0 (`asyncio_mode = "auto"`), Starlette `TestClient` [VERIFIED: 02-VALIDATION.md:21] |
| Config file | `backend/pyproject.toml` (`[tool.pytest.ini_options]`) |
| Quick run command | `cd backend && uv run --extra dev pytest tests/services tests/api tests/db -q` |
| Full suite command | `cd backend && uv run --extra dev pytest -q && uv run --extra dev ruff check app/ tests/` |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|--------------|
| WATCH-01 | GET returns the 10 defaults with price and change %; null price tolerated when cache empty | api | `cd backend && uv run --extra dev pytest tests/api/test_watchlist_api.py -k list -q` | Wave 0 |
| WATCH-02 | Add PYPL: 200, row present, ticker in `source.get_tickers()`, lower-case and padded input normalised; malformed gives 400 `invalid_ticker`; `validate_ticker` False gives 404 `unknown_ticker` | service + api | `... tests/services/test_watchlist.py -k add -q` and `tests/api/test_watchlist_api.py -k add -q` | Wave 0 |
| WATCH-03 | Second add gives 400 `duplicate_watchlist`; row count unchanged | service + api | `... -k duplicate -q` | Wave 0 |
| WATCH-04 | Remove existing: 200, row gone; remove absent: 400 `not_in_watchlist` | service + api | `... -k remove -q` | Wave 0 |
| WATCH-05 | Buy 1 of a watchlist ticker, remove it: position row remains, ticker still in `source.get_tickers()`, `cache.get(t)` not None | service | `... tests/services/test_watchlist.py -k position -q` | Wave 0 |
| WATCH-06 | Remove a ticker with no position: not in `source.get_tickers()`, `cache.get(t) is None` | service | `... -k stops_tracking -q` | Wave 0 |
| WATCH-07 | Route handlers call `services.watchlist.add_ticker` / `remove_ticker` (reference check on the route module); same for reset | unit | `... tests/api/test_watchlist_api.py -k shared_service -q` | Wave 0 |
| RESET-01 | After trades, reset: cash 10000.0, positions, trades and snapshots rows removed (compare to non-zero before) | service + api | `... tests/services/test_reset.py -k clears -q` | Wave 0 |
| RESET-02 | After removing a default, adding PYPL and holding TSLA/PYPL, reset: watchlist equals defaults, `set(source.get_tickers())` equals the defaults | service + api | `... -k restores -q` | Wave 0 |
| CHAT-08 | Insert chat_messages rows directly, reset, count 0 | service | `... tests/services/test_reset.py -k chat -q` | Wave 0 |

Additional tests worth including:
- Atomicity: make `db.seed_watchlist` raise inside reset (monkeypatch) and assert positions, cash, chat and watchlist are unchanged (rollback), then assert the tracked set still matches the DB.
- Failed add untracks: make the insert path raise (or use a duplicate) and assert the transient ticker is not tracked.
- Mutation check (execution-time, not committed): delete the `await sync_tracked` line in `remove_ticker` and confirm the WATCH-05/06 tests fail; restore it.
- Use count deltas and `source.get_tickers()` membership, not absolute snapshot counts, per Pitfall 4.

### Sampling Rate
- **Per task commit:** `cd backend && uv run --extra dev pytest tests/services tests/api tests/db -q`
- **Per wave merge:** `cd backend && uv run --extra dev pytest -q && uv run --extra dev ruff check app/ tests/`
- **Phase gate:** full suite and ruff green, plus a live smoke: `uv run uvicorn app.main:app --port 8000`, then curl `POST /api/watchlist`, `DELETE`, `POST /api/portfolio/reset`; Ctrl+C shows "Application shutdown complete" with no traceback.

### Wave 0 Gaps
- [ ] `backend/tests/services/test_watchlist.py`, `test_reset.py` (new)
- [ ] `backend/tests/api/test_watchlist_api.py`, `test_reset_api.py` (new)
- [ ] `FrozenSource`, `make_source`, `frozen_client` already planned by Phase 2; Phase 3 depends on them and creates no new fixture beyond optional helpers
- Framework install: none

## Security Domain

`security_enforcement` is not set to false in config (key absent = enabled). [ASSUMED: not re-read this session beyond the earlier read of `.planning/config.json`.]

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | by design, no login (PLAN.md) |
| V3 Session Management | no | no sessions |
| V4 Access Control | no (single user); note A6 | none; reset is intentionally unauthenticated |
| V5 Input Validation | yes | `normalize_ticker` (ASCII regex fullmatch before upper-casing), pydantic body model, parameterised SQL |
| V6 Cryptography | no | none |

### Known Threat Patterns for FastAPI + sqlite3

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| SQL injection via ticker | Tampering | `?` placeholders only; the reset table list is a constant tuple, never user input |
| Unicode lookalike ticker bypass (e.g. non-ASCII letters) | Tampering | `normalize_ticker` ASCII-only regex, applied before upper-casing (Phase 2 T-02 item) |
| Upstream error text echoed to client | Information Disclosure | `ensure_price` raises `market_unavailable` with a fixed generic detail |
| Check-then-act race producing duplicate rows | Tampering | `conn` check inside the write lock plus `UNIQUE(user_id, ticker)` backstop (proven to raise `IntegrityError` and roll back) |
| Unauthenticated destructive reset (CSRF-style call from another local page) | Tampering / DoS | accepted risk for a local single-user simulator (A6); no cookie auth exists, so classic CSRF has no session to ride |
| Partial reset on failure | Tampering | single transaction, rollback on any exception, `sync_tracked` in `finally` |

Suggested threat IDs continue from Phase 2 (T-02-01..T-02-15): use T-03-01.. in the plans.

## Sources

### Primary (HIGH confidence)
- In-repo source read this session or earlier in the same research: `backend/app/db/database.py`, `backend/app/db/schema.sql`, `backend/app/config.py`, `backend/app/services/tracking.py`, `backend/app/main.py`, `backend/app/market/*`, `backend/tests/conftest.py`, `backend/tests/api/conftest.py`
- `.planning/phases/02-portfolio-trading-and-snapshots/02-01-PLAN.md` lines 322-346 (re-read this session), `02-02-PLAN.md`, `02-03-PLAN.md`, `02-RESEARCH.md`, `02-VALIDATION.md` (re-read this session)
- `.planning/REQUIREMENTS.md` (WATCH-01..07, RESET-01/02, CHAT-08; re-read via grep this session) and `.planning/STATE.md`
- `planning/PLAN.md` (section 8 API, section 7 schema, trade rules, error contract)
- Executable probe of sqlite3 behaviour against a temporary database, run this session (output quoted above)

### Secondary (MEDIUM confidence)
- Prior implementation (gitignored `prior-impl/`) for the shape of `watchlist.py`, `reset_portfolio`, used as a reference only

### Tertiary (LOW confidence)
- None

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, nothing new is added
- Architecture: HIGH, same pattern as the Phase 2 trade path, and the DB behaviours were proven
- Pitfalls: HIGH for the ones with a probe (stale reader, ordering, rowcount, rollback); MEDIUM for Massive cache behaviour (A5)
- Phase 2 symbol signatures: MEDIUM until Phase 2 is executed (A1)

**Research date:** 2026-11-19
**Valid until:** until Phase 2 execution changes any listed signature (re-verify at the start of Phase 3 planning); otherwise 30 days
