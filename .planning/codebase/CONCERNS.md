---
last_mapped_commit: 0244411a3df483378df7fed41f443c7424d5da18
last_mapped_at: 2026-11-18
---
# Codebase Concerns

**Analysis Date:** 2026-11-18

## Tech Debt

**Most of the product is unbuilt:**
- Issue: Only the market data package exists (`backend/app/market/`). There is no FastAPI app entry point, no database or schema code, and no portfolio, watchlist, chat or LLM code. The `backend/db/` directory has no source. `frontend/`, `test/`, `scripts/` and the Dockerfile are empty or absent. `planning/PLAN.md` section 11a lists the increments to build.
- Files: `backend/app/`, `backend/db/`, `frontend/`, `test/`
- Impact: There is no runnable app. `create_stream_router` in `backend/app/market/stream.py` is not mounted anywhere.
- Fix approach: Follow the increments in `planning/PLAN.md` section 11a, starting with the backend skeleton.

**Demo script sits in the backend root:**
- Issue: `backend/market_data_demo.py` (272 lines) is a standalone script outside `app/` and `tests/`.
- Impact: Low. It can drift from the real API.
- Fix approach: Move it to a `scripts/` directory or delete it once the real app exists.

**Massive client keeps its own ticker list:**
- Issue: `MassiveDataSource._tickers` in `backend/app/market/massive_client.py` is separate from the watchlist and positions. The PLAN says the cache covers the union of watchlist and open positions, but nothing yet keeps these in sync.
- Impact: `remove_ticker` also removes the price from the cache. Removing a watchlist ticker that still has a position would drop its price unless the caller handles it.
- Fix approach: When the portfolio service is added, only call `remove_ticker` when the ticker is in neither the watchlist nor the positions.

## Known Bugs

None confirmed. The risks below are inferred from reading the code and have not been reproduced.

## Security Considerations

**Secrets handling:**
- Risk: `.env` carries `ANTHROPIC_AUTH_TOKEN` and `MASSIVE_API_KEY`. `.env` and `.env.example` both exist at the repo root.
- Files: `.gitignore`
- Current mitigation: PLAN says `.env` is gitignored.
- Recommendations: Confirm `.env` is listed in `.gitignore` and `.env.example` holds no real values.

**No input validation layer yet:**
- Risk: Ticker validation (1-5 characters from A-Z, `.` and `-`) is not implemented in any code. The Massive client passes the ticker straight into an API call.
- Files: `backend/app/market/massive_client.py`
- Recommendations: Validate at the API boundary before calling `validate_ticker`.

**Unbounded SSE connections:**
- Risk: Each client holds a polling loop in `generate_events` in `backend/app/market/stream.py`. There is no connection cap or auth, which is acceptable for a single-user local app.

## Performance Bottlenecks

**SSE polls the cache at the interval:**
- Problem: `generate_events` wakes every 0.5s per client and calls `is_market_closed`, which takes the cache lock twice (`cache.version` and `seconds_since_change`). `request.is_disconnected()` is also awaited each loop.
- Files: `backend/app/market/stream.py`
- Impact: Negligible for a few clients.
- Improvement path: Use an `asyncio.Event` set on cache writes if the client count grows.

**Full payload on each change:**
- Problem: `build_payload` serializes every ticker on every version bump. The simulator updates every ~500ms.
- Files: `backend/app/market/stream.py`, `backend/app/market/cache.py`

## Fragile Areas

**Massive snapshot parsing:**
- Files: `backend/app/market/massive_client.py`
- Why fragile: `parse_snapshot` reads SDK fields through `getattr` and relies on units (`sip_timestamp` in nanoseconds, `min.timestamp` in milliseconds). The SDK or API can change these without notice. Failures are matched by substring (`NOT_FOUND`, `NOT_AUTHORIZED` in `str(e)`).
- Safe modification: Run `backend/tests/market/test_massive.py` (411 lines) after any change.
- Test coverage: Mocked only. There is no live check against the real API.

**Stale-market detection:**
- Files: `backend/app/market/cache.py`, `backend/app/market/stream.py`
- Why fragile: `_last_change_at` starts at construction time and only moves when a price value changes. If Massive returns the same prices (the market is closed), `market_closed` becomes true after 60s. With a free plan at a 15s poll that is intended. If the cache is empty at startup, the flag still reads as stale after 60s.

**Failed first poll:**
- Files: `backend/app/market/massive_client.py`
- Why fragile: `start()` swallows the first-poll failure and logs it. The app then runs with an empty cache, and trades or valuations will find no prices. Callers must handle a missing price.

**Single-process assumption:**
- Files: `backend/app/market/cache.py`
- Why fragile: The cache and background tasks live in memory, so the server must run with exactly one uvicorn worker. This is not enforced in code.

## Scaling Limits

**Massive free tier:**
- Limit: 5 calls/min. Polling uses 4, leaving 1 for `validate_ticker`. Per `massive_client.py`, free plans may not include the snapshot endpoint at all, so real data may need a paid plan.

## Dependencies at Risk

**`massive` SDK:**
- Risk: A recently renamed package (formerly Polygon.io). It is pinned in `backend/uv.lock`. Model classes are imported from `massive.rest.models`, which may change between releases.

## Missing Critical Features

- FastAPI app and lifespan, SQLite schema and seed, portfolio and trade service, watchlist endpoints, reset, chat and LLM path, frontend, Dockerfile, start/stop scripts, E2E tests. All are listed in `planning/PLAN.md`.

## Test Coverage Gaps

**Everything outside the market package:**
- What's not tested: The tests are in `backend/tests/market/` only. There are no API route, portfolio, DB or LLM tests, because that code does not exist yet.
- Risk: Low today, high once the rest is built.
- Priority: Medium. Write the portfolio service tests first, as PLAN increment 2 specifies.

**Real integration:**
- What's not tested: The Massive client against the live API, and SSE reconnection in a browser.
- Files: `backend/app/market/massive_client.py`, `backend/app/market/stream.py`
- Priority: Low until an API key is in use.

---

*Concerns audit: 2026-11-18*
