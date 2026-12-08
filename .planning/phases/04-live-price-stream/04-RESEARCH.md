# Phase 4: Live Price Stream - Research

**Researched:** 2026-11-19
**Domain:** FastAPI SSE endpoint wired to an existing in-memory price cache
**Confidence:** HIGH

## User Constraints

No CONTEXT.md exists for this phase (the user chose to plan from research and requirements only). No locked decisions, discretion areas or deferred ideas. Scope fence from the invoking prompt: only SSE-01..03; no frontend changes, no chat, no container work, no rewrite of the market data layer.

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| SSE-01 | `GET /api/stream/prices` streams `text/event-stream`, one batched JSON event about every 500 ms; `prices` covers every watchlist ticker and open position | `stream.py` already does this; only the mount in `main.py` is missing. Tracked-set rule already enforced by Phase 3 `sync_tracked`. Live check: 24 data events in 12 s, 10 default tickers |
| SSE-02 | Each ticker entry has `price`, `previous_price`, `timestamp`, `direction`, `daily_change_percent` (existing `PriceUpdate.to_dict()` shape) | `models.py:51-63` `to_dict()` emits all, plus `baseline`, `change`, `change_percent`. No change needed |
| SSE-03 | Each event has `market_closed`: always `false` for simulator; for Massive `true` only when no price changed for more than 60 s | `stream.py:53-58` `is_market_closed` + `cache.py:82-85` `seconds_since_change`. Already implemented; needs one integration-level test with a real cache clock |
</phase_requirements>

## Summary

The market data layer already contains a complete, tested SSE implementation (`backend/app/market/stream.py`). It emits the batched `{"prices": {...}, "market_closed": bool}` event, sends a `retry:` line first, sends a change-driven event (cache version or `market_closed` flip), sends a keepalive comment after 15 s of silence, and stops when the client disconnects. The single reason `GET /api/stream/prices` returns 404 today is that `create_stream_router` is never included in `backend/app/main.py`. Phase 4 is therefore a wiring phase: about 4 changed lines in `main.py`, plus tests that exercise the mounted route (none exist today: all 14 existing stream tests call `generate_events`/`build_payload`/the endpoint function directly, never through the app).

The one real design point is the mount. `create_stream_router(cache, source)` needs the cache and source at construction time, but `main.py` creates them inside the lifespan (after the router would have to be included). The simplest verified fix is to create `app.state.cache` and `app.state.source` in `create_app()` instead of the lifespan, then include the router there. I trialled exactly that: the full suite passed (337 passed), `curl -N` on port 8001 returned 10 tickers, `market_closed:false`, correct headers and ~0.5 s cadence. The trial was reverted; the working tree is unchanged.

Two gotchas matter for planning: (1) `TestClient` and `httpx.ASGITransport` both hang forever on an endless SSE route (both proven here), so the mounted-route test must call the route endpoint with a stand-in request and consume `response.body_iterator`; (2) uvicorn does not shut down while an SSE client is connected unless `--timeout-graceful-shutdown N` is set (proven: no exit in 8 s without it, exit in 2.14 s with it). The container phase must carry that flag; Phase 4 only needs to document it.

**Primary recommendation:** In `create_app()`, move `PriceCache()` and `create_market_data_source()` out of the lifespan onto `app.state`, call `app.include_router(create_stream_router(app.state.cache, app.state.source))`, keep the existing `StreamingResponse` implementation, and add `backend/tests/api/test_stream_api.py` covering the mounted route, the tracked-set criterion and the Massive 60 s boundary with a patched cache clock.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Price production (simulator / Massive poll) | API / Backend (market source background task) | - | Writes the shared cache; already built |
| Tracked set = watchlist + open positions | API / Backend (`services/tracking.py` `sync_tracked`) | Database (SQLite lists) | Phase 3 keeps the source, and so the cache, in sync after each write |
| Batching and cadence (~500 ms) | API / Backend (`stream.py` generator) | - | Reads cache version every `interval` seconds |
| `market_closed` flag | API / Backend (`stream.py` + `cache.seconds_since_change`) | - | Derived server-side so the client stays dumb |
| Reconnect on drop | Browser / Client (`EventSource` native retry) | API sends `retry: 1000` | Frontend scope (Phase 5); backend only supplies the retry hint |

## Standard Stack

No new packages. Everything needed is installed and in `backend/pyproject.toml`.

### Core
| Library | Version (installed) | Purpose | Why Standard |
|---------|---------------------|---------|--------------|
| fastapi | 0.128.7 | Router and `StreamingResponse` | Already the app framework [VERIFIED: `uv pip list`] |
| starlette | 0.52.1 | `StreamingResponse`, `Request.is_disconnected` | Underlies FastAPI [VERIFIED: `uv pip list`] |
| uvicorn | 0.40.0 | ASGI server | Already used [VERIFIED: `uv pip list`] |

### Supporting (test only)
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pytest | 9.0.2 | Test runner | [VERIFIED: `uv pip list`] |
| pytest-asyncio | 1.3.0 | Async tests, `asyncio_mode = "auto"` | [VERIFIED: `uv pip list`; `pyproject.toml` `[tool.pytest.ini_options]`] |
| httpx | 0.28.1 | Installed, but NOT usable for endless SSE (see Pitfall 1) | Other API tests only |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `StreamingResponse` | `fastapi.sse.EventSourceResponse` / `ServerSentEvent` (FastAPI 0.135.0+) | Native helper adds 15 s ping comments, `Cache-Control: no-cache`, `X-Accel-Buffering: no` for free [CITED: github.com/fastapi/fastapi docs/en/docs/tutorial/server-sent-events.md]. Imports fine on 0.135.0 and 0.165.0 in an isolated env [VERIFIED: `uv run --no-project --with fastapi==0.135.0`]. NOT in installed 0.128.7 (no `sse.py` in the package; grep for `EventSourceResponse` found nothing). Adopting it means bumping FastAPI, and Starlette from 0.52.1 to 1.x (a major version), and re-validating the completed market layer. Recommendation: do not migrate in Phase 4 (see Open Question 1) |

**Installation:** none.

## Package Legitimacy Audit

No external packages are installed by this phase. Audit not applicable.

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
 Simulator task (500 ms)  or  Massive poller (15 s)
            |  cache.update(...)  -> bumps cache.version,
            v                        resets _last_change_at only if a price VALUE changed
      PriceCache (in memory, app.state.cache)
            ^
            | sync_tracked (Phase 3) adds/removes tickers after trades,
            |   watchlist edits and reset  => cache = watchlist UNION positions
            |
 EventSource / curl -N --GET /api/stream/prices--> stream_prices(request)
                                                      |
                                       StreamingResponse(generate_events(...))
                                                      |
   yield "retry: 1000\n\n"   (once)                   |
   loop while not request.is_disconnected():          |
       version/closed changed? -> yield "data: {prices, market_closed}\n\n"
       idle >= 15 s?          -> yield ": keepalive\n\n"
       sleep(0.5)
```

### Recommended Project Structure
No new modules. Changes are limited to:
```
backend/app/main.py                    # create state in create_app(), include stream router
backend/tests/api/test_stream_api.py   # NEW: mounted-route tests
```

### Pattern 1: Mounting (existing routers vs the stream router)
**What:** Existing routers are module-level `APIRouter` objects included in `create_app()` and read `request.app.state` per request. The stream router is a factory that closes over the cache and source, so it must be built when both exist.
**Current code** [VERIFIED: backend/app/main.py:20-53]:
```python
async def lifespan(app: FastAPI):
    app.state.cache = PriceCache()
    app.state.source = create_market_data_source(app.state.cache)
    ...
def create_app() -> FastAPI:
    app = FastAPI(title="FinAlly", lifespan=lifespan)
    register_handlers(app)
    app.include_router(health.router)
    app.include_router(portfolio.router)
    app.include_router(watchlist.router)
    return app
```
**Recommended change (trialled: 337 passed, live curl OK, then reverted):**
```python
from app.market import PriceCache, create_market_data_source, create_stream_router

async def lifespan(app: FastAPI):
    db = Database(db_path())          # cache/source creation lines removed here
    ...                               # rest unchanged

def create_app() -> FastAPI:
    app = FastAPI(title="FinAlly", lifespan=lifespan)
    app.state.cache = PriceCache()
    app.state.source = create_market_data_source(app.state.cache)
    register_handlers(app)
    app.include_router(health.router)
    app.include_router(portfolio.router)
    app.include_router(watchlist.router)
    app.include_router(create_stream_router(app.state.cache, app.state.source))
    return app
```
**Why this is safe with existing tests:** every test that fakes the source patches `app.main.create_market_data_source` before calling `create_app()` [VERIFIED: tests/api/conftest.py:30, test_health.py:74, test_shutdown.py:24,60,129, test_snapshot_startup.py:50]. Lifespan order is unchanged (`source.start` after `db.init`, `source.stop` before `db.close`).
**Side effect to know:** the module-level `app = create_app()` at `main.py:56` now builds the cache and source at import time. `MassiveDataSource.__init__` constructs a `RESTClient` (no network call) [VERIFIED: massive_client.py:80-92]. `start()` still happens in the lifespan.
**Fallback if the planner dislikes import-time construction:** a thin `app/routes/stream.py` that reads `request.app.state` at request time and calls `generate_events(state.cache, state.source, request)` (I proved this pattern works against the real lifespan: 4 data events, status 200). It leaves `create_stream_router` and its tests unused, which is why it is not the primary recommendation.
**Rejected:** including the router inside the lifespan (the earlier `prior-impl` approach). It adds a duplicate route each time a reused app starts up and the route is missing before startup.

### Pattern 2: Event format and cadence (already implemented)
[VERIFIED: stream.py:61-65, 80-98]
```python
body = {"prices": prices, "market_closed": is_market_closed(cache, source)}
return f"data: {json.dumps(body)}\n\n"
```
Observed on the live server (port 8001, simulator): first chunk `retry: 1000`, then data events at 0.05, 0.56, 1.08, 1.58 s; 24 data events in 12 s; 10 tickers; `market_closed` false; response headers `cache-control: no-cache`, `x-accel-buffering: no`, `content-type: text/event-stream; charset=utf-8`.

### Anti-Patterns to Avoid
- **Testing the endless route with `TestClient.get` or `httpx` + `ASGITransport`:** both never return (see Pitfall 1).
- **A second `market_closed` mechanism:** the cache already tracks last price change; do not add a clock to the source or the stream.
- **Resending unchanged data every 500 ms for Massive:** the frontend appends one sparkline point per event [VERIFIED: frontend/lib/usePrices.ts:27-37], so repeats would pad sparklines with flat points.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| SSE generator, payload, `market_closed` | A new stream module or a second payload builder | Existing `app/market/stream.py` | Complete, covered by 14 tests, validated live |
| "Last price change" time | A timestamp on the source or in the stream | `PriceCache.seconds_since_change()` | Only resets when a price value changes, new ticker also resets [VERIFIED: cache.py:51-52; tests/market/test_cache.py:146-171] |
| Disconnect detection | Custom socket handling | `await request.is_disconnected()` (already used) | Starlette's non-blocking check [VERIFIED: starlette/requests.py:312-324] |
| Keepalive comments | Extra timers | Existing `KEEPALIVE` after 15 s idle | Already in the generator |

## Common Pitfalls

### Pitfall 1: Endless-stream tests hang
**What goes wrong:** `TestClient.get("/api/stream/prices")` and `httpx.AsyncClient(transport=ASGITransport(app))` never return. Starlette's TestClient and httpx's ASGI transport both buffer the whole response body before returning.
**Proof:** TestClient probe killed by `timeout 20` (exit 124); httpx probe hit its own `asyncio.wait_for(..., 6)` timeout. Source: `starlette/testclient.py:287-337` (body written to a `BytesIO`, returned only after `response_complete`) and `httpx/_transports/asgi.py:128-185` (`body_parts`).
**How to avoid:** Look up the route in `app.routes`, call its `endpoint` with a stand-in request that disconnects after N checks, then consume `response.body_iterator`. Proven in-process against the real app (passes). Use the existing `FakeRequest` pattern from `tests/market/test_stream.py:27-38`.
**Warning signs:** a test that "runs forever" in CI.

### Pitfall 2: uvicorn will not shut down with an open SSE connection
**What goes wrong:** On Ctrl+C / SIGTERM, uvicorn waits for open requests; an SSE request never ends.
**Proof:** With an open client and no timeout, the server was still running 8 s after `should_exit`; with `timeout_graceful_shutdown=2` it stopped in 2.14 s and logged `Cancel 1 running task(s), timeout graceful shutdown exceeded` plus a `CancelledError` traceback (cosmetic). The CLI flag exists: `--timeout-graceful-shutdown INTEGER` [VERIFIED: `uvicorn --help`].
**How to avoid:** Any command that runs the app (the container CMD in the later container phase, E2E compose, manual checks) should pass `--timeout-graceful-shutdown 2` or similar. Phase 4 only documents this in its verification notes; do not add container work.

### Pitfall 3: Test clock patches `time.time` globally
**What goes wrong:** Existing cache tests do `monkeypatch.setattr("app.market.cache.time.time", ...)` [VERIFIED: test_cache.py:147,156,165]. Because `app.market.cache.time` is the `time` module itself, this patches `time.time` for the whole process while the test runs.
**How to avoid:** Use it only in short synchronous tests (asyncio's loop uses `time.monotonic`, so the generator's own timers are unaffected), and let monkeypatch undo it. Never combine it with a running TestClient lifespan.

### Pitfall 4: Boundary of "more than 60 seconds"
The rule is strict `>`: `source.is_live_market and cache.seconds_since_change() > STALE_AFTER_SECONDS` [VERIFIED: stream.py:58]. At exactly 60.0 s it is still `false`. A re-write of an unchanged price does not reset the clock; a changed price or a new ticker does. Test all three.

### Pitfall 5: Cadence is change-driven, not clock-driven
The generator sends only when `cache.version` or `market_closed` changes. With the simulator the cache changes every 0.5 s, so events arrive about every 0.5 s (generator and simulator both sleep 0.5 s, so occasional phase slips happen; a skipped tick is harmless). With Massive, events arrive only per poll (default 15 s) plus a keepalive comment line. That matches SSE-01's criterion on the default simulator; see Open Question 2 for Massive.

### Pitfall 6: Things that are NOT problems here (checked)
- Empty cache: sends `{"prices": {}, "market_closed": false}` [VERIFIED: test_stream.py:56-59, 99-103].
- Ticker leaves the cache mid-stream: `cache.remove` bumps the version, next event omits it [VERIFIED: cache.py:70-74; test_stream.py:126-135]. Frontend replaces `prices` wholesale, so it disappears from the UI.
- JSON NaN: `json.dumps` default would emit invalid `NaN`, but prices are `round(price, 2)` floats from GBM or Massive; no defensive handling is warranted per project rules.
- Event framing `data: <json>\n\n` is single-line JSON (`test_single_line_event`).
- Unrelated flaky test: `tests/services/test_valuation.py::test_latest_snapshot_matches_valuation` failed in 2 of 4 runs (full suite once, isolated file once) and passed otherwise. It does not touch the stream. Root cause not investigated (probably ordering by `recorded_at` ties); do not let it block Phase 4 gating, but mention it in verification.

## Code Examples

### In-process test of the mounted route (proven, then deleted)
```python
# tests/api/test_stream_api.py  (pattern proven to pass against the real app)
import json
from app.config import DEFAULT_TICKERS

class OneShot:
    """Request stand-in: connected for N is_disconnected checks, then gone."""
    client = None
    def __init__(self, checks):
        self.n = checks
    async def is_disconnected(self):
        self.n -= 1
        return self.n < 0

async def first_data(app):
    route = next(r for r in app.routes if getattr(r, "path", "") == "/api/stream/prices")
    response = await route.endpoint(OneShot(1))
    events = [e async for e in response.body_iterator]
    return json.loads(events[1][len("data: "):])   # events[0] is the retry line

def test_stream_follows_tracked_set(frozen_client):
    c = frozen_client
    assert set(c.portal.call(first_data, c.app)["prices"]) == set(DEFAULT_TICKERS)
    c.post("/api/portfolio/trade", json={"ticker": "PYPL", "quantity": 1, "side": "buy"})
    assert "PYPL" in c.portal.call(first_data, c.app)["prices"]      # off-watchlist, traded
    c.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 1, "side": "buy"})
    c.delete("/api/watchlist/AAPL")                                   # held, removed
    c.delete("/api/watchlist/GOOGL")                                  # not held, removed
    body = c.portal.call(first_data, c.app)
    assert "AAPL" in body["prices"] and "GOOGL" not in body["prices"]
    assert body["market_closed"] is False
```
Uses `frozen_client` from `tests/api/conftest.py:24-35` (FrozenSource, AAPL at 100.0, 30 s snapshot tick disabled).

### Massive 60 s boundary with a real cache clock (to add; not yet run)
```python
# Source pattern: tests/market/test_cache.py:146-171 (patch app.market.cache.time.time)
def test_massive_closed_only_after_60s_without_change(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr("app.market.cache.time.time", lambda: now[0])
    cache = PriceCache()
    cache.update("AAPL", 190.0)
    live = MassiveDataSource("k", cache)            # unstarted, no network (as test_stream.py:78)
    now[0] += 60.0
    assert is_market_closed(cache, live) is False   # exactly 60 s: not closed
    now[0] += 0.01
    assert is_market_closed(cache, live) is True
    cache.update("AAPL", 190.0)                     # same value: clock not reset
    assert is_market_closed(cache, live) is True
    cache.update("AAPL", 191.0)                     # changed value: reset
    assert is_market_closed(cache, live) is False
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `StreamingResponse` + hand-built `data:` lines | `fastapi.sse.EventSourceResponse` + `ServerSentEvent` | FastAPI 0.135.0 [CITED: FastAPI SSE tutorial] | Native, auto keepalive and headers. Latest FastAPI is 0.165.0, Starlette 1.10.0 [VERIFIED: pypi.org JSON]. Installed 0.128.7 / 0.52.1 do not have it |

**Deprecated/outdated:** nothing in the current stream code is deprecated in the installed versions.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Keeping change-driven events for Massive (events only per poll, plus keepalives) satisfies the intent of SSE-01 "about every 500 ms" | Pitfall 5 / Open Question 2 | If the user wants a fixed 500 ms cadence on Massive too, the generator must resend the unchanged batch, which also pads frontend sparklines |
| A2 | Not migrating to `EventSourceResponse` in Phase 4 is acceptable despite the global "use latest APIs" instruction | Alternatives / Open Question 1 | User may want the native helper; requires a FastAPI/Starlette upgrade and re-validation |
| A3 | The flaky `test_valuation` failure is unrelated to this phase and pre-existing | Pitfall 6 | If Phase 4 changes ordering of fixtures it could appear more often; the cause was not proven |

## Open Questions

1. **Native `EventSourceResponse` vs existing `StreamingResponse`?**
   - Known: native helper exists from FastAPI 0.135.0; installed is 0.128.7; the existing implementation works (337 tests, live curl).
   - Unclear: whether the user wants the upgrade now.
   - Recommendation: keep `StreamingResponse` for Phase 4 (scope fence: wire, do not rewrite a validated layer; the upgrade also moves Starlette to 1.x). Offer the migration as a separate follow-up. Planner may want a one-line confirmation checkpoint.

2. **Cadence on Massive.**
   - Known: with Massive the cache changes once per poll, so events are per-poll; Phase 4 success criterion 1 is stated for the simulator.
   - Unclear: whether a fixed 500 ms resend is wanted for Massive.
   - Recommendation: keep change-driven; no code change.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| uv | all commands | yes | used throughout | - |
| Python | backend | yes | 3.12 (venv) | - |
| curl | live check `curl -N` | yes | used | - |
| Port 8000 | default dev port | no (held by Windows svchost, per prompt) | - | Use 8001 for live checks |
| Port 8001 | live checks | yes (free after probes) | - | - |
| Network / Massive key | Massive live data | not needed | - | Massive path tested with unstarted source and patched clock |

**Missing dependencies with no fallback:** none.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2 + pytest-asyncio 1.3.0 (`asyncio_mode = "auto"`) |
| Config file | `backend/pyproject.toml` `[tool.pytest.ini_options]`, `testpaths = ["tests"]` |
| Quick run command | `cd backend && uv run --extra dev pytest tests/market/test_stream.py tests/api/test_stream_api.py -q` |
| Full suite command | `cd backend && uv run --extra dev pytest -q` (plus `uv run --extra dev ruff check app/ tests/`) |

Baseline before any change: `uv run --extra dev pytest tests/market -q` gives 188 passed (includes the 14 stream tests in `tests/market/test_stream.py`, all passing). Full suite: 336 passed, 1 failed in one run (flaky `test_valuation`, unrelated); 337 passed with the trial `main.py` wiring. Ruff: all checks passed.

### Phase Requirements to Test Map
| Req / Criterion | Behavior | Test Type | Automated Command | File Exists? |
|-----------------|----------|-----------|-------------------|-------------|
| SSE-01 / SC1 | Route is mounted; response is `text/event-stream`, `Cache-Control: no-cache`; first chunk `retry:`, then a `data:` event whose `prices` has all 10 defaults | integration (in-process) | `uv run --extra dev pytest tests/api/test_stream_api.py -q` | Wave 0 |
| SSE-01 / SC1 | Cadence ~500 ms on the simulator | live check | `curl -sN -m 12 http://127.0.0.1:8001/api/stream/prices \| grep -c '^data:'` expect about 24 | manual (baseline 24 measured) |
| SSE-01 / SC3 | Held-but-unwatched and traded-off-watchlist tickers stay; removed unheld ticker disappears | integration | `pytest tests/api/test_stream_api.py::test_stream_follows_tracked_set` | Wave 0 |
| SSE-01 | Generator unit behaviour (retry, change-driven, removal pushed, keepalive, disconnect stop) | unit | `pytest tests/market/test_stream.py -q` | exists (14 tests, pass) |
| SSE-02 / SC2 | Entry keys include `price`, `previous_price`, `timestamp`, `direction`, `daily_change_percent` | unit + integration | `pytest tests/market/test_stream.py::TestPayload::test_shape`; add key assertion in the mounted-route test | unit exists; integration Wave 0 |
| SSE-03 / SC2 | `market_closed` present in every event, `false` on simulator | unit + integration | `pytest tests/market/test_stream.py::TestMarketClosed`; assert in mounted-route test | unit exists; integration Wave 0 |
| SSE-03 / SC4 | Massive: `true` only after more than 60 s with no price value change (strict `>`, unchanged rewrite does not reset, changed value resets) | unit with real cache clock | `pytest tests/market/test_stream.py::TestMarketClosedClock -q` | Wave 0 (existing tests patch `seconds_since_change`, bypassing the cache clock) |
| SSE-03 / SC4 | Event is pushed when only `market_closed` flips | unit | `pytest tests/market/test_stream.py::TestKeepaliveAndClosedFlag::test_event_sent_when_market_closed_flips` | exists |

### Sampling Rate
- **Per task commit:** `cd backend && uv run --extra dev pytest tests/market/test_stream.py tests/api -q`
- **Per wave merge:** `cd backend && uv run --extra dev pytest -q` and `uv run --extra dev ruff check app/ tests/`
- **Phase gate:** full suite green (ignoring the known flaky `test_valuation` only if it passes on rerun), then one live check: `cd backend && DB_PATH=/tmp/p.db uv run uvicorn app.main:app --port 8001 --timeout-graceful-shutdown 2`, `curl -N http://127.0.0.1:8001/api/stream/prices` showing batched events at about 500 ms with all ten tickers

### Wave 0 Gaps
- [ ] `backend/tests/api/test_stream_api.py`: mounted-route test (route registered, headers, first data event has the 10 defaults, entry keys, `market_closed` false) and the tracked-set test above (SSE-01, SSE-02, SSE-03, SC1-3)
- [ ] One test class with a real cache clock and an unstarted `MassiveDataSource` for the 60 s boundary (SC4). Add to `tests/market/test_stream.py` (or the new file)
- [ ] No framework install needed; no new fixtures (reuse `frozen_client`)
- [ ] Decide wiring and update `tests/api/test_health.py` only if it asserts route lists (it asserts `/api/health` and `/api/portfolio/trade` are present; adding a route does not break it)

## Security Domain

Applies: `security_enforcement` is enabled in `.planning/config.json` (ASVS level 1).

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | App is single-user by design (PLAN.md section 1) |
| V3 Session Management | no | No sessions |
| V4 Access Control | no | No auth by design; read-only stream of simulated data |
| V5 Input Validation | no | Endpoint takes no query, path or body parameters |
| V6 Cryptography | no | None involved |
| V12/V13 Resource and API | yes | Each open SSE client holds a polling generator; accepted for a single-user local app; keepalive plus `is_disconnected` clean up dropped clients |

### Known Threat Patterns

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Many idle SSE connections exhausting the server | Denial of service | Accepted risk (single user, localhost); generator exits on disconnect |
| Error text leaking upstream details | Information disclosure | Stream sends only cache data; no upstream error text is emitted |
| Shutdown hang from open connections | Denial of service | `--timeout-graceful-shutdown` (Pitfall 2) |

## Project Constraints (from CLAUDE.md)

- Be simple; work in small incremental steps and validate each; do not over-engineer or program defensively.
- Use `uv run` (never `python3`) and `uv add` (never `pip`); backend tests via `uv run --extra dev pytest`.
- No emojis in code, prints or logs; clear docstrings, sparse other comments; short modules and functions.
- Identify root cause with evidence before fixing (relevant to the unexplained flaky `test_valuation`).
- PLAN.md: single process, one uvicorn worker (price cache is in memory); `GET /api/stream/prices` is one batched event per tick; all API on port 8000 (dev machine uses 8001 because of svchost).
- Treat PLAN.md section 6 SSE description as source of truth: events carry price, previous price, timestamp, change direction and daily change %.

## Frontend Contract Check (read only, no changes recommended)

[VERIFIED: frontend/lib/usePrices.ts:23-37, frontend/lib/types.ts:1-8]: the hook opens `new EventSource("/api/stream/prices")`, parses `JSON.parse(e.data)`, reads `data.prices` (object keyed by ticker) and `data.market_closed`, and each entry's `price`. The `Price` type declares `ticker`, `price`, `previous_price`, `baseline`, `daily_change_percent`, `direction`. All are emitted by the backend. Mismatches: **none**. Notes only: the `Price` type omits `timestamp`, `change`, `change_percent` (extra JSON fields are harmless); the leading `retry: 1000` line and `: keepalive` comments do not fire `onmessage`; the hook appends one sparkline point per event, which is why change-driven events are preferable.

## Sources

### Primary (HIGH confidence)
- Local source, read this session: `backend/app/market/stream.py`, `cache.py`, `models.py`, `interface.py`, `massive_client.py`, `simulator.py`, `__init__.py`, `factory.py`, `backend/app/main.py`, `routes/health.py`, `routes/watchlist.py`, `services/tracking.py`, `tests/market/test_stream.py`, `tests/api/conftest.py`, `tests/api/test_shutdown.py`, `tests/conftest.py`, `frontend/lib/usePrices.ts`, `frontend/lib/types.ts`, `.planning/REQUIREMENTS.md` lines 78-80
- Installed package source: `starlette/testclient.py`, `starlette/requests.py`, `starlette/responses.py`, `httpx/_transports/asgi.py`
- Executed probes (all temporary, removed; `main.py` restored): mounted-route ASGI read, TestClient timeout (exit 124), httpx timeout, uvicorn shutdown with and without `timeout_graceful_shutdown`, live `curl -N` on 8001, in-process mounted-route pytest (1 passed), full suite with trial wiring (337 passed)

### Secondary (MEDIUM confidence)
- FastAPI SSE tutorial (raw GitHub, `docs/en/docs/tutorial/server-sent-events.md`): native `EventSourceResponse`, added in 0.135.0, 15 s ping, `Cache-Control: no-cache`, `X-Accel-Buffering: no`. Context7 was unavailable (requires authentication), so this came from the FastAPI repo docs
- PyPI JSON: latest fastapi 0.165.0, starlette 1.10.0

### Tertiary (LOW confidence)
- None

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, no new packages; versions read from the venv
- Architecture: HIGH, mount trialled end to end
- Pitfalls: HIGH, hang behaviours reproduced with evidence; the flaky test cause is unproven (flagged)

**Research date:** 2026-11-19
**Valid until:** 30 days (stable; only the FastAPI upgrade question is time-sensitive)
