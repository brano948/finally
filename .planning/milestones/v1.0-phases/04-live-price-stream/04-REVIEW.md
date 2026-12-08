---
phase: 04-live-price-stream
reviewed: 2026-11-20T00:00:00Z
depth: standard
files_reviewed: 5
files_reviewed_list:
  - backend/README.md
  - backend/app/main.py
  - backend/tests/api/test_health.py
  - backend/tests/api/test_stream_api.py
  - backend/tests/market/test_stream.py
findings:
  critical: 0
  warning: 2
  info: 3
  total: 5
  necessity: 0
status: issues_found
---

# Phase 04: Code Review Report

**Reviewed:** 2026-11-20
**Depth:** standard
**Files Reviewed:** 5
**Status:** issues_found

## Summary

I reviewed `main.py` (stream router wiring), the two stream test modules, the health and lifespan tests, and the README. `app/market/stream.py` and `cache.py` were read for context only. The wiring itself is correct. The router receives the same cache and source that the lifespan starts and stops. Lifespan teardown order is sound: cancel the snapshot task, stop the source, close the DB. I found no security issues and no logic bugs in `main.py`.

The problems are operational. The README says a shutdown flag is required, but the documented run command omits it and so does the Containerfile CMD. A few test and doc items are inconsistent.

## Warnings

### WR-01: Container CMD lacks the `--timeout-graceful-shutdown` flag the README calls required

**File:** `backend/README.md:31,38` (cross-file: `Containerfile` CMD, last line)
**Issue:** The README states that uvicorn must be started with `--timeout-graceful-shutdown 2`, because an open SSE client otherwise blocks shutdown. The generator in `stream.py` only exits when `request.is_disconnected()` turns true, and uvicorn without a timeout waits for open connections.
- The "Running the Server" command at line 31 omits the flag, so the documented command contradicts the note below it.
- The `Containerfile` CMD (`uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1`) also omits it. With a browser tab open, `podman stop` will hang until SIGKILL after the default 10 s. The lifespan teardown (`source.stop()`, `db.close()`) then never runs, so the DB is not closed cleanly.

**Fix:**
```bash
uv run uvicorn app.main:app --port 8000 --timeout-graceful-shutdown 2
```
```dockerfile
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--timeout-graceful-shutdown", "2"]
```
Also add a test that shuts the app down while a stream generator is open.

### WR-02: No test covers the lifespan with an active stream, or the real HTTP path

**File:** `backend/tests/api/test_stream_api.py:29-41`
**Issue:** The route is exercised by calling `route.endpoint(FakeRequest)` directly, bypassing Starlette's `StreamingResponse` and ASGI send path. Nothing verifies these through the mounted app:
- the `Connection: keep-alive` header
- the `retry:` line and keepalive as they go over the wire
- clean shutdown of the app with a connected client (the case WR-01 describes)

A regression such as the router not being included, wrong header wiring, or the response failing in `__call__` would pass these tests. The docstring justifies this by saying a TestClient GET never returns. That limit can be avoided with `httpx.AsyncClient` plus `ASGITransport` and `async with client.stream(...)`, reading the first event and then closing. Alternatively, run the app under a real uvicorn on a non-8000 port.
**Fix:** Add one streaming test, for example:
```python
async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as c:
    async with c.stream("GET", STREAM_PATH) as r:
        assert r.headers["content-type"].startswith("text/event-stream")
        async for line in r.aiter_lines():
            if line.startswith("data:"):
                break
```
Note that `ASGITransport` does not run lifespan, so reuse the `frozen_client` setup.

## Info

### IN-01: README structure and tests listings are stale

**File:** `backend/README.md:8-26`
**Issue:** The Structure section lists only `routes/health.py` and `services/tracking.py`, but the tree also has `routes/portfolio.py`, `routes/watchlist.py`, `errors.py`, and `services/{portfolio,pricing,reset,snapshots,tickers,watchlist}.py`. The `main.py` line omits the snapshot task and error handlers. The `tests/api/` line mentions only "Health route, startup, Massive key logging and the failure path", while the directory also holds stream, portfolio, watchlist, reset and shutdown tests. `tests/services` and `tests/llm` are not listed.
**Fix:** Update the tree and test listings. Keep them terse, per the README conciseness rule.

### IN-02: Duplicated `FakeRequest` and mixed asyncio markers in test modules

**File:** `backend/tests/api/test_stream_api.py:15-26`, `backend/tests/market/test_stream.py:27-38,88,165`
**Issue:** `FakeRequest` is defined twice with the same behaviour. The only difference is the constructor default (`connected_checks` is 0 in one file, 1 in the other). `test_stream.py` also mixes `@pytest.mark.asyncio` on some classes with none on `TestRouter`. `TestRouter.test_endpoint_returns_event_stream` is async and only runs because `asyncio_mode = "auto"` is set, so the markers are redundant and inconsistent.
**Fix:** Move `FakeRequest` to `tests/conftest.py` or a helper module. Drop the redundant markers.

### IN-03: Test timings depend on real sleeps

**File:** `backend/tests/market/test_stream.py:167-172`, `backend/tests/api/test_stream_api.py:57,67`
**Issue:** `test_keepalive_sent_when_idle` relies on wall-clock sleeps (`interval=0.01`, `keepalive=0.02`, 6 checks). It passes only if elapsed time reaches 20 ms within 6 iterations, which is fragile on a loaded CI box. Each `read_event` in `test_stream_api.py` uses the router's default 0.5 s interval, so the file spends about 0.5 s per read, with four reads in `test_stream_follows_tracked_set` alone, doing nothing.
**Fix:** For keepalive, patch `time.monotonic` in `app.market.stream`, or pass a `keepalive` of 0 so the branch is deterministic. For the API tests, build the app with a small stream interval, or call `generate_events` with `interval=0.001`.

---

_Reviewed: 2026-11-20_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
