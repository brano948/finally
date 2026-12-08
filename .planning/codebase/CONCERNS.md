---
last_mapped_commit: 015b4f3d6409b16b23d6d51b7060e19de71a4767
last_mapped_at: 2026-11-18
---
# Codebase Concerns

**Analysis Date:** 2026-11-18

## Tech Debt

**Real LLM path untested:**
- Issue: The configured token expired (401), so the native structured output, forced tool call and JSON-text fallbacks in `backend/app/llm/client.py` have never run against the real gateway. Only `LLM_MOCK=true` is exercised.
- Files: `backend/app/llm/client.py`, `backend/app/services/chat.py`
- Impact: Gateway or model support for `messages.parse(output_format=...)` is unknown. The `ask()` loop catches bare `Exception` from every strategy, so an auth failure (401) is retried three times and surfaces only as a generic `chat_unavailable` ("did not return a usable reply").
- Fix approach: Obtain a valid token and run each strategy once. Treat auth errors (`anthropic.AuthenticationError`) as a distinct, immediate error instead of falling through.

**No `backend/tests/llm` or `backend/tests/services` tests:**
- Issue: These directories contain only `__pycache__`. Service logic is covered only indirectly through `backend/tests/api/`.
- Files: `backend/tests/llm/`, `backend/tests/services/`
- Impact: PLAN.md asks for portfolio unit tests (P&L, edge cases) and LLM parsing tests. Regressions in `backend/app/services/portfolio.py` and `backend/app/llm/client.py` are caught only at the API level.
- Fix approach: Add service-level tests for `apply_buy` and `apply_sell`, and for the three LLM strategies with a stubbed client.

**Reads are outside the write lock (race in trades):**
- Issue: `apply_buy` and `apply_sell` read cash and position via `db.query_one`, inside the `db.write()` block but through the shared connection. `execute_trade` also awaits `ensure_price` before taking the lock, so the price can be stale by the time of the fill.
- Files: `backend/app/services/portfolio.py`, `backend/app/db/database.py`
- Impact: Safe today because there is a single shared connection and the lock serialises writers. The reads are not isolated if another connection or thread is introduced.
- Fix approach: Keep the single-connection design. Document it, and re-read the price inside the lock if concurrency grows.

**Stray artifacts in the repo:**
- Issue: A file named `NUL` at the repo root (a Windows redirect artifact, untracked). `__pycache__/*.pyc` files exist (gitignored). `frontend/tsconfig.tsbuildinfo` and `frontend/out` are build outputs.
- Files: `NUL`, `frontend/tsconfig.tsbuildinfo`, `frontend/out`
- Impact: `NUL` is a reserved device name on Windows. It can break `git add -A` and some tools.
- Fix approach: Delete `NUL` (for example `rm ./NUL` from Git Bash). Confirm that `tsbuildinfo` and `out` are gitignored.

## Known Bugs

**Windows localhost forwarding to the Podman WSL machine is broken:**
- Symptoms: `http://localhost:8000` is not reachable from the Windows host although the container runs.
- Files: `scripts/start_windows.ps1`, `scripts/stop_windows.ps1`, `Containerfile`
- Trigger: Run the container via `podman run -p 8000:8000` on Windows with the WSL-backed machine.
- Workaround: Reach the app through the WSL machine IP. Verify whether the port forward works and document the workaround in the README. E2E tests (`test/playwright.config.ts`) running from the Windows host are affected.

**Snapshot loop is not cancelled cleanly:**
- Symptoms: `task.cancel()` in the lifespan (`backend/app/main.py`) is never awaited. A cancelled task may be mid-write when `db.close()` runs.
- Files: `backend/app/main.py`, `backend/app/services/snapshots.py`
- Trigger: Shutdown during a snapshot write.
- Workaround: None needed in normal use. Await the task after cancelling.

## Security Considerations

**Unauthenticated, single-user API:**
- Risk: Any client that can reach port 8000 can trade, reset the portfolio, or read chat history.
- Files: `backend/app/routes/portfolio.py`, `backend/app/routes/chat.py`
- Current mitigation: Intended for local use only (PLAN.md). The container binds `0.0.0.0` inside the container only.
- Recommendations: Publish the port as `127.0.0.1:8000:8000`. Do not expose the app publicly.

**Static file serving:**
- Risk: Path traversal through the SPA fallback.
- Files: `backend/app/main.py`
- Current mitigation: The path is resolved and checked with `root.resolve() in file.parents`, which is correct.
- Recommendations: Keep the check. Add a traversal test.

**Secrets:**
- `.env` exists and is gitignored (confirmed with `git check-ignore`). Only `.env.example` should be committed. The LLM error text at `backend/app/llm/client.py` logs exception messages that may include gateway details.

**Dynamic SQL:**
- `reset_portfolio` interpolates table names in an f-string. The names are a hardcoded tuple, so it is safe. Do not pass user input to it.

## Performance Bottlenecks

**Synchronous SQLite in async handlers:**
- Problem: `Database.query` and `write` run blocking `sqlite3` calls on the event loop.
- Files: `backend/app/db/database.py`, `backend/app/services/portfolio.py`
- Cause: One shared connection with `check_same_thread=False`. Every `get_portfolio` call is also made from `record_snapshot`.
- Improvement path: Fine at single-user scale. Use `asyncio.to_thread` if queries grow slow.

**Unbounded snapshot growth:**
- Problem: A snapshot is written every 30 seconds, plus one per trade. Nothing prunes old rows, while the history endpoint only returns the last 24 hours.
- Files: `backend/app/services/snapshots.py`, `backend/app/services/portfolio.py`
- Improvement path: Add periodic deletion of rows older than 24 hours, or downsample them.

**Frontend sparklines at 2 Hz:**
- Problem: Ten Recharts sparklines re-render on every SSE tick. PLAN.md flags this as a known risk.
- Files: `frontend/components/`, `frontend/app/page.tsx`
- Improvement path: Memoize the components and disable chart animation. Only revisit the charting library if it measures slow.

## Fragile Areas

**Tracked-ticker sync:**
- Files: `backend/app/services/tracking.py`, `backend/app/services/portfolio.py`, `backend/app/services/watchlist.py`
- Why fragile: The source must track the union of watchlist and positions. `execute_trade` and `reset_portfolio` call `sync_tracked` after the write, in a `finally` block. Any new code path that changes positions or the watchlist must call it, or prices will vanish from the cache.
- Safe modification: Route all position and watchlist changes through the existing services.

**Massive error mapping:**
- Files: `backend/app/services/pricing.py`, `backend/app/market/massive_client.py`
- Why fragile: Only `ensure_price` maps `BadResponse` to `market_unavailable`. Other call sites (the watchlist add path) must do the same. The free-tier limit is 5 calls per minute, and polling uses 4 of them.
- Test coverage: `backend/tests/market/test_massive.py` uses mocks only. It has not been run against the live API.

**Error code mismatch with the contract:**
- Files: `backend/app/main.py`, `backend/app/errors.py`
- Why fragile: The code adds `invalid_request`, `chat_unavailable` and `market_unavailable`. PLAN.md lists only seven codes. The frontend must handle the extras.

## Scaling Limits

**Single process, in-memory state:**
- Current capacity: One uvicorn worker (`--workers 1` in `Containerfile`), one user (`DEFAULT_USER`).
- Limit: The price cache, background tasks and the SQLite write lock are per-process. Multiple workers would duplicate the simulator and break the lock.
- Scaling path: Move to a shared store and a separate market data process.

## Dependencies at Risk

**`ghcr.io/astral-sh/uv:latest` in `Containerfile`:**
- Risk: Unpinned image tag, so builds are not reproducible.
- Migration plan: Pin a uv version tag.

**Anthropic SDK structured output API:**
- Risk: `client.messages.parse(output_format=...)` depends on the SDK version and on gateway support (unverified).
- Migration plan: The forced-tool and JSON-text fallbacks already exist. Verify them with a live token.

## Missing Critical Features

**Verified end-to-end real LLM chat:**
- Problem: See Tech Debt. Only mock mode is validated.
- Blocks: Final acceptance of the chat feature.

## Test Coverage Gaps

**Real LLM and Massive paths:**
- What's not tested: Live Anthropic calls and live Massive responses.
- Files: `backend/app/llm/client.py`, `backend/app/market/massive_client.py`
- Risk: Gateway incompatibilities show up only in production use.
- Priority: High

**Service and LLM unit tests:**
- What's not tested: Direct unit tests for portfolio math and LLM strategy fallback (empty test dirs).
- Files: `backend/tests/services/`, `backend/tests/llm/`
- Priority: Medium

**E2E breadth and Windows host runs:**
- What's not tested: `test/e2e/app.spec.ts` is a single 98-line file. PLAN.md lists about ten scenarios (SSE reconnect, missing token, reset). The Windows forwarding bug blocks running it from the host.
- Priority: Medium

**Frontend tests:**
- What's not tested: Only a minimal set exists in `frontend/__tests__/`. The flash animation and portfolio calculations should be confirmed there.
- Priority: Low

---

*Concerns audit: 2026-11-18*
