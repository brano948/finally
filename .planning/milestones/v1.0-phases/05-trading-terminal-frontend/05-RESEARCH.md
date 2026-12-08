# Phase 5: Trading Terminal Frontend - Research

**Researched:** 2026-11-20
**Domain:** Next.js 16 static export + React 19 + Recharts 3 + Tailwind 4, served by FastAPI; native EventSource
**Confidence:** HIGH for the repo state, backend contract, static serving and EventSource behaviour (all measured in this session); MEDIUM for the library recommendations (registry and installed docs only, no Context7)

## Summary

An untracked frontend scaffold already exists in `frontend/` (flat layout: `app/`, `components/`, `lib/`, `__tests__/`). At baseline it passes `npm test` (4/4), `npm run lint` (exit 0), `npx tsc --noEmit` (exit 0) and `npm run build` (static export to `frontend/out/`). I served that export from a scratch copy of the backend with an SPA fallback handler and drove it in headless Chromium. The happy path works end to end: $10,000 header, 10 streaming rows, sparklines, the click-to-chart, buy (cash falls, position row, heatmap cell), sell, reset, a 200 for an unknown deep path, and about 59 fps at 2 Hz.

Measurement also found four real defects:

1. **The price flash is close to invisible.** It peaks at alpha about 0.04-0.075 instead of 0.35, because the 500 ms transition also runs on the way in and the class is removed after 60 ms.
2. **The connection dot never turns red when the backend is down.** It stays yellow indefinitely. When the stream returns a non-200 it turns red and never recovers without a page reload, because EventSource gives up for good.
3. **`lib/types.ts` does not match the real backend.** For example it declares `pnl_percent` where the backend sends `pct_change`, and `pct_change` is a fraction, not a percent.
4. **The root `.gitignore` line `lib/` silently ignores `frontend/lib/`.** Committing `frontend/` as it stands would drop the API client, types and hooks. This already happened on the agent-teams branch: commit 6c5bbb5 tracks zero `src/lib` files, yet its components import `@/lib/...`.

The backend has no static serving yet. I tested three ways to add it against the real 344-test suite. A Starlette 404 exception handler that serves the file or `index.html` for non-`/api` GET/HEAD requests, and otherwise delegates to the existing JSON handler, keeps the suite green; the one failure was the known flaky test. A catch-all `GET /{path:path}` route breaks two existing 405 contract tests. `StaticFiles(html=True)` mounted at `/` returns HTML for `/api/nope` and a 404 status for deep paths.

**Primary recommendation:** Adapt the existing flat scaffold rather than rebuild it. The first plan anchors the root `.gitignore`, removes boilerplate and commits the baseline. The next plan adds the 404-handler SPA fallback (`STATIC_DIR`, skipped when the directory is absent). Then fix flash, connection status and types one panel at a time, each with a vitest test.

## Project Constraints (from CLAUDE.md)

- Simple, incremental steps; validate each one before moving on. No over-engineering and no defensive programming; use exception handlers only where needed.
- Use the latest library APIs as of now, verified against the registry or docs rather than memory.
- Python: always `uv run ...` and `uv add ...`, never `python3` or `pip`. Backend tests: `uv run --extra dev pytest`; lint: `uv run --extra dev ruff check app/ tests/`.
- No emojis in code, print statements or logging. Docstrings should be short and clear, with few other comments. Keep modules and functions short and the README concise.
- Identify the root cause with evidence before fixing anything.
- PLAN.md: static Next.js export (`output: 'export'`) served by FastAPI on port 8000. Unknown non-`/api` paths fall back to `index.html`. The process is single-worker.
- PLAN.md §10: native `EventSource` on `/api/stream/prices`. Recharts is the only charting dependency (revisit only if 10 sparklines at 2 Hz prove too slow). Tailwind CSS with a custom dark theme. A dev rewrite proxies `/api` to `localhost:8000`. All calls go to the same origin, with no CORS.
- PLAN.md §2: colours `#ecad0a` (accent), `#209dd7` (blue), `#753991` (purple, submit buttons); backgrounds near `#0d1117` or `#1a1a2e`; no pure black.
- PLAN.md §12: frontend unit tests are a minimal set (flash trigger, portfolio calculations). E2E covers the rest, in Phase 7.
- `frontend/AGENTS.md` (written by `next dev`): "This is NOT the Next.js you know... Read the relevant guide in `node_modules/next/dist/docs/` before writing any code." Executors should consult the bundled docs, as this research did.

<user_constraints>
## User Constraints (from CONTEXT.md)

No CONTEXT.md exists for this phase; the user chose to continue without one. Locked decisions come only from CLAUDE.md, planning/PLAN.md, REQUIREMENTS.md and STATE.md (summarised above and in `<phase_requirements>`).

### Locked Decisions
- From STATE.md: the frontend must handle the extra error codes `invalid_request` (400), `market_unavailable` (502) and `chat_unavailable` (503).
- From STATE.md: the frontend phase "is planned as several plans, one panel at a time".
- From STATE.md Phase 3: `GET /api/watchlist` returns a bare list with null value keys for uncached tickers; POST and DELETE return 200 with `{ticker}`. Reset returns 200 with `cash_balance` only and records no snapshot.
- From STATE.md Phase 2: trade success returns 200 with `id, ticker, side, quantity, price, executed_at`; history is a bare list of `total_value, recorded_at` for the last 24 hours.

### Claude's Discretion
- Adopt, adapt or rebuild the scaffold, and flat vs `src/` layout (recommendation below, not decided).
- Component structure, layout grid, flash mechanics, chart point storage.

### Deferred Ideas (OUT OF SCOPE)
- UI-13 and UI-14 (chat panel) belong to Phase 6. Containerfile, start/stop scripts and Playwright E2E belong to Phase 7.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Scaffold status (measured) | Research Support |
|----|-------------|----------------------------|------------------|
| UI-01 | FastAPI serves the export at `/`; unknown non-`/api` path returns `index.html` | **Missing** (backend has no static serving) | Pattern 1 (404-handler fallback, suite verified) |
| UI-02 | Header: live total value, cash, connection dot green/yellow/red | **Partial**: total and cash are live; the dot never reaches red on an outage and never recovers after CLOSED | Pattern 2 (status state machine), EventSource findings |
| UI-03 | Watchlist price, daily change %, sparkline capped at 120 | **Satisfied** (`appendPoint` caps at `MAX_POINTS = 120`; 15 vertices after about 4 s) | Keep; add an optional timestamp-dedupe note |
| UI-04 | Flash green/red, fading about 500 ms via CSS transition | **Wrong**: peak alpha about 0.04 (target 0.35); fade is not visible | Pattern 3 (instant-on, 500 ms fade-out), verified in Chromium |
| UI-05 | Click ticker shows larger price-over-time chart | **Satisfied** ("Chart - MSFT" after click); x-axis is index-only | Optional: store `{t, price}` for a time axis |
| UI-06 | Recharts treemap sized by weight, colored by P&L % vs avg cost | **Satisfied** (`heat-AAPL` `data-fill` red rgba after buy); relies on a client-recomputed `pnl_percent` | Pattern 4; fix types to the backend `pct_change` |
| UI-07 | P&L chart from `/api/portfolio/history`, $10,000 baseline | **Partial**: one point draws no line; the `ReferenceLine y=10000` can fall outside the auto domain | `ifOverflow="extendDomain"`, dots when there are few points |
| UI-08 | Positions table with 6 columns | **Satisfied** (`pos-AAPL` row text "AAPL5$189.76$189.73-$0.15-0.02%") | Keep |
| UI-09 | Trade bar, no confirmation, panels update | **Satisfied** (buy cash $9,051.20, sell removes the row) | Keep; show the error `detail` (already shown) |
| UI-10 | Single Reset action refreshes to the default state | **Satisfied** (cash $10,000.00, 10 rows after reset) | Keep |
| UI-11 | "market closed" label only while `market_closed` is true | **Satisfied** in code (`Header.tsx` renders on `props.marketClosed`); 0 occurrences on the simulator | Unit test with a fake payload |
| UI-12 | Dark terminal theme, colours, Tailwind, wide-screen first, tablet usable | **Mostly satisfied** (screenshot matches the palette); tablet not measured. The fixed `grid-cols-[minmax(320px,1fr)_2fr_minmax(280px,1fr)]` includes the Phase 6 chat column | Add a breakpoint check at 1024 px |
| TEST-03 | Frontend tests: flash trigger, portfolio calculations (heatmap % and totals) | **Partial**: 4 tests exist, but the flash test asserts the broken 60 ms timing and there is no heatmap-percentage or weight test | Validation Architecture |

**Roadmap success criteria:**

1. **Partial.** Static serving and SPA fallback are missing in the backend, and the dot does not turn red or recover after CLOSED. The rest works.
2. **Partial.** The flash is not visible. Watchlist, sparkline cap and market-closed label work.
3. **Satisfied.**
4. **Mostly satisfied.** The P&L chart shows nothing at one snapshot, and on a fresh database there is a startup row plus the post-trade row, so it holds two points only after the trade.
5. **Partial.** Reset works. The tests exist but do not cover heatmap percentages, and the flash test encodes the broken timing.
</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Serving `index.html`, `_next/*` assets, SPA fallback | API / Backend (FastAPI) | CDN/Static (build output) | Single origin and port; the export has no server |
| Price stream, `market_closed` flag | API / Backend (existing SSE) | Browser (EventSource) | Already built in Phase 4; the UI only consumes it |
| Connection status (green/yellow/red) | Browser | — | Derived from EventSource events and readyState plus a client timer |
| Flash, sparkline and main-chart history (120 points) | Browser | — | PLAN.md: accumulated client-side since page load |
| Live total value and position P&L between REST refreshes | Browser | API (authoritative `GET /api/portfolio`) | Recompute from SSE prices for the live feel; refetch after each mutation |
| Trade, watchlist, reset validation and execution | API / Backend | Browser (displays `detail`) | Shared service functions; the client sends raw input |
| Portfolio history (P&L chart) | Database / Backend | Browser (poll every 30 s and after trades) | Snapshots are written server-side |

## Backend Contract the UI Consumes (read from code, confirmed with TestClient)

**SSE `GET /api/stream/prices`.** [VERIFIED: backend/app/market/stream.py:19-22, 61-65, 80, 91-97]
- The stream starts with `yield f"retry: {RETRY_MS}\n\n"`, where `RETRY_MS = 1000`.
- An event is sent only when the cache version or the closed flag changes. Its body is `body = {"prices": prices, "market_closed": is_market_closed(cache, source)}`, built from `prices = {ticker: update.to_dict() ...}`.
- After 15 s of silence it sends the keepalive comment `KEEPALIVE = ": keepalive\n\n"`.
- `to_dict()` has these keys. [VERIFIED: backend/app/market/models.py:53-63]

  ```
  "ticker", "price", "previous_price", "baseline", "timestamp", "change", "change_percent", "daily_change_percent", "direction"
  ```

  `timestamp` is "Unix seconds" (line 21), `daily_change_percent` is already a percent (×100, line 40), and `direction` is one of "up", "down" or "flat" (lines 44-49).
- **Every event carries every cached ticker**, including tickers whose price did not change in that event. Pitfall 3 covers what this means for the flash.

**REST shapes**, observed via TestClient on a temporary database in this session:

| Endpoint | Status | Body |
|----------|--------|------|
| `GET /api/watchlist` | 200 | bare list; item keys `daily_change_percent, direction, previous_price, price, ticker, timestamp` (all value keys null while uncached) |
| `POST /api/portfolio/trade` `{ticker, quantity, side}` | 200 | `executed_at, id, price, quantity, side, ticker` |
| `GET /api/portfolio` | 200 | `cash_balance, positions, total_value, unrealized_pnl`; position keys `avg_cost, current_price, market_value, pct_change, quantity, ticker, unrealized_pnl` |
| `GET /api/portfolio/history` | 200 | bare list of `{recorded_at, total_value}`, oldest first |
| `POST /api/watchlist` (duplicate) | 400 | `{'error': 'duplicate_watchlist', 'detail': 'AAPL is already on the watchlist'}` |
| `DELETE /api/watchlist/PYPL` (absent) | 400 | `{'error': 'not_in_watchlist', 'detail': 'PYPL is not on the watchlist'}` |
| `POST /api/portfolio/reset` | 200 | `cash_balance` only |

`pct_change` is a **fraction**: `"pct_change": (price - row["avg_cost"]) / row["avg_cost"],` [VERIFIED: backend/app/services/portfolio.py value_position, read this session]. `get_portfolio` rounds it to 6 places. `cash_balance` and `total_value` are rounded to 2 places.

**Error codes.** [VERIFIED: backend/app/errors.py:12-23]

```
"invalid_ticker": 400, "invalid_quantity": 400, "invalid_request": 400, "insufficient_cash": 400,
"insufficient_shares": 400, "duplicate_watchlist": 400, "not_in_watchlist": 400,
"unknown_ticker": 404, "market_unavailable": 502, "chat_unavailable": 503,
```

The framework handlers add two more codes, and unexpected exceptions get a fixed 500 body. [VERIFIED: backend/app/errors.py:47, 54]
- 404 and 405 map to `{404: "not_found", 405: "method_not_allowed"}`, and any other status to `"http_error"`.
- An unhandled exception returns `{"error": "internal_error", "detail": "unexpected server error"}` with status 500.

Every error body has `detail`. The scaffold `api.ts` throws `Error(body.detail ?? body.error ?? ...)`, which is enough for this UI.

**Scaffold type mismatches.** [VERIFIED: frontend/lib/types.ts:1-34]
- `Price` declares `ticker, price, previous_price, baseline, daily_change_percent, direction`. It is missing `timestamp`, `change` and `change_percent`.
- `Position` declares `pnl_percent: number;`, but the backend sends `pct_change` as a fraction.
- `WatchItem` declares only `ticker`, but the backend sends five more nullable keys.
- `Portfolio` and `Snapshot` match.

`page.tsx` hides the `Position` mismatch by recomputing `pnl_percent` from live prices, so the UI works but the type is wrong.

## Standard Stack

Installed versions come from `npm ls --depth=0` and `node_modules/*/package.json`. Latest versions come from `npm view <pkg> version` on 2026-11-20.

### Core
| Library | Declared / installed | Latest | Purpose | Why |
|---------|---------------------|--------|---------|-----|
| next | 16.4.6 | 16.4.6 | App Router static export | PLAN.md stack; bundled docs under `node_modules/next/dist/docs/` |
| react / react-dom | 19.3.0 | 19.3.1 | UI | Current; a patch bump is optional |
| recharts | ^3.11.0 / 3.11.0 | 3.11.0 | Sparklines, line charts, Treemap | PLAN.md: the only charting dependency |
| tailwindcss | 4.3.3 | 4.3.5 | Styling, `@theme` tokens | PLAN.md |
| @tailwindcss/turbopack | 4.3.3 | 4.3.5 | Tailwind v4 loader for Turbopack (used by the scaffold) | Official tailwindlabs package (README in node_modules); see Alternatives |

### Supporting (tests)
| Library | Declared / installed | Latest | Purpose |
|---------|---------------------|--------|---------|
| vitest | ^5.1.1 / 5.1.1 | 5.1.1 | Test runner (`vitest run`) |
| jsdom | ^31.0.1 | 31.0.1 | DOM environment |
| @testing-library/react | ^16.3.3 | 16.3.3 | Rendering and queries |
| @testing-library/jest-dom | ^7.0.1 | 8.0.0 | `toHaveClass` matchers via `@testing-library/jest-dom/vitest` |
| @vitejs/plugin-react | ^6.3.0 | 6.3.0 | JSX transform for vitest |
| eslint-config-next | 16.4.6 | 16.4.6 | `core-web-vitals` and `typescript` flat configs |

Keep the declared versions. No new package is needed for this phase. Do not bump `@testing-library/jest-dom` to 8.x or TypeScript to 7.x in this phase: both are majors that were not tested here. `typescript` installed is 5.9.3 and the latest is 7.0.2.

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `@tailwindcss/turbopack` rule in `next.config.ts` | `@tailwindcss/postcss` + `postcss.config.mjs` | The PostCSS route is the one **documented by Next** (`node_modules/next/dist/docs/01-app/01-getting-started/11-css.md:28-60`: `npm install -D tailwindcss @tailwindcss/postcss`). The Turbopack loader is documented only in Tailwind's own README and is newer (`npm view @tailwindcss/turbopack time.created` = 2026-07-31). The scaffold's route builds and styles correctly (built CSS contains the Geist fonts and the theme classes). My scratch build of the PostCSS route failed for an environmental reason (a Turbopack root error from a junctioned node_modules), so **no observation** either way for that route. Recommendation: keep the working Turbopack rule; switching is optional. |
| Recharts sparklines | Hand-drawn SVG polyline | Only if performance fails. Measured: 59.3 fps and 4 long tasks totalling 245 ms over 10 s with 10 sparklines and the main chart at 2 Hz, so it is not needed. |
| `ResponsiveContainer` | Recharts 3 `responsive` prop on the chart | `responsive?: boolean` exists in `recharts/types/util/types.d.ts:1445` ("similar to ResponsiveContainer but without the need for an extra wrapper"). Either works; keep the scaffold's `ResponsiveContainer`. |

**Installation:** none (dependencies are already installed and locked in `frontend/package-lock.json`).

## Package Legitimacy Audit

Ran `gsd-tools query package-legitimacy check --ecosystem npm ...` on 2026-11-20. The `SUS` verdicts all have the single reason `too-new`, because the latest versions were published in the past few weeks. These are long-established projects with very high download counts, and no package has a postinstall script (`npm view <pkg> scripts.postinstall` was empty).

| Package | Registry | Age (created) | Weekly downloads | Source repo | Verdict | Disposition |
|---------|----------|---------------|------------------|-------------|---------|-------------|
| next | npm | 2011 | 99.2M | github.com/vercel/next.js | SUS (too-new release) | Already installed and locked; keep |
| react / react-dom | npm | — | 275M / 260M | github.com/react/react | OK | Approved |
| recharts | npm | 2015 | 71.0M | github.com/recharts/recharts | SUS (too-new release) | Already installed and locked; keep |
| tailwindcss | npm | — | 190.8M | github.com/tailwindlabs/tailwindcss | SUS (too-new release) | Keep |
| @tailwindcss/turbopack | npm | 2026-07-31 | 3.1M | github.com/tailwindlabs/tailwindcss | SUS (too-new) | Keep; maintainers reinink, adamwathan, malfaitrobin (Tailwind Labs) |
| @tailwindcss/postcss | npm | — | 62.5M | tailwindlabs | SUS (too-new release) | Only if switching routes |
| vitest | npm | 2021 | 195M | — | SUS (too-new release) | Keep |
| jsdom | npm | 2011 | 166.7M | — | SUS (too-new release) | Keep |
| @testing-library/react | npm | 2019 | 101.5M | — | OK | Approved |
| @testing-library/jest-dom | npm | — | 103.9M | — | SUS (too-new release) | Keep the installed 7.x |
| @vitejs/plugin-react | npm | — | 142.3M | — | SUS (too-new release) | Keep |

**Packages removed due to [SLOP] verdict:** none.
**Packages flagged as suspicious [SUS]:** the ones above, all with reason `too-new` only. This phase installs nothing new; the lockfile already pins them. If the planner adds any `npm install` step, it should add a `checkpoint:human-verify` before it.

## Architecture Patterns

### System Architecture Diagram

```
Browser (static export, client components)
  page.tsx
   |-- usePrices() --EventSource--> GET /api/stream/prices --(cache.version)--> PriceCache <-- simulator/Massive
   |      |  onmessage: prices, market_closed -> per-ticker series (<=120) -> Watchlist rows, Sparklines, MainChart
   |      |  onopen/onerror/readyState + timer -> status -> Header dot
   |-- refresh() --fetch--> GET /api/watchlist, /api/portfolio, /api/portfolio/history
   |      |  positions x live SSE price -> PositionsTable, Heatmap (weight, P&L%), Header total
   |-- TradeBar --POST /api/portfolio/trade--> execute_trade --> refresh()
   |-- Watchlist add/remove --POST/DELETE /api/watchlist--> refresh()
   |-- Header Reset --POST /api/portfolio/reset--> refresh()
   `-- every 30 s --GET /api/portfolio/history--> PnlChart (baseline 10000)

FastAPI (one process, port 8000)
  routers: /api/health, /api/portfolio*, /api/watchlist*, /api/stream/prices
  404 handler: GET/HEAD non-/api -> file under STATIC_DIR or index.html; everything else -> JSON contract
```

### Recommended Project Structure (keep the flat layout)

```
frontend/
├── app/            # layout.tsx, page.tsx (state wiring), globals.css (@theme, flash classes)
├── components/     # Header, Watchlist, Sparkline, MainChart, Heatmap, PnlChart, PositionsTable, TradeBar, Panel
├── lib/            # api.ts, types.ts, format.ts, usePrices.ts, portfolio.ts (pure math), flash.ts (pure fn)
└── __tests__/      # flash.test.tsx, portfolio.test.ts, status.test.ts
backend/app/
└── frontend.py     # mount_frontend(app, root): SPA 404 handler (new)
```

**Flat vs `src/`.** Flat matches the existing `tsconfig.json` paths (`"@/*": ["./*"]`), `vitest.config.ts` (`alias "@": resolve(__dirname)`) and the e2e assumptions. `src/` only adds a level and would require changes to tsconfig, the vitest alias and `globals.css` scanning. The `lib/` gitignore problem hits both layouts, because an unanchored `lib/` matches at any depth. Recommendation: keep flat.

**Adopt, adapt or rebuild.**
- *Adopt as-is* fails UI-01, UI-02 and UI-04 and commits wrong types.
- *Rebuild* throws away about 890 lines that build, lint and work end to end, and it contradicts "small increments".
- *Adapt* means a baseline commit plus targeted fixes per panel, each with a test. Recommended, though not decided.

### Pattern 1: SPA fallback via the 404 exception handler (UI-01)

**What:** Register a Starlette `HTTPException` handler after `register_handlers`. For a 404 on GET/HEAD whose path does not start with `/api/`, serve the file under the static root if it exists, otherwise `index.html`. All other cases delegate to the existing `http_error_handler`, so the JSON contract is unchanged.

**Why this pattern:** I tested three variants on a scratch copy of the backend against the real suite (`uv run --extra dev pytest -q`):

| Variant | `/deep/path` | `/api/nope` | `GET /api/portfolio/trade` | Suite |
|---------|--------------|-------------|----------------------------|-------|
| 404 handler (recommended) | 200 HTML | 404 JSON `not_found` | 405 JSON | 343 passed, 1 failed (known flaky `test_latest_snapshot_matches_valuation`) |
| Catch-all `@app.get("/{path:path}")` (prior-impl) | 200 HTML | 404 JSON | **404** (should be 405) | **2 failed**: `test_wrong_method_405_contract`, `test_reset_route_is_post_only_with_error_envelope` |
| `app.mount("/", StaticFiles(html=True))` | **404** HTML | **404 HTML** | 404 HTML | breaks the contract (`out/404.html` is served for every miss) |

The catch-all fails because a GET route matching every path pre-empts Starlette's 405 for `GET` on POST-only routes. StaticFiles in html mode serves `404.html` with status 404 directly and never raises (Starlette 0.52.1 `StaticFiles.get_response`, source read this session).

```python
# backend/app/frontend.py -- shape verified on a scratch copy; names are suggestions
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from app.errors import http_error_handler


def mount_frontend(app: FastAPI, root: Path) -> None:
    """Serve the static export; unknown non-API GET paths return index.html."""
    if not (root / "index.html").is_file():
        return
    root = root.resolve()

    async def spa_or_json(request: Request, exc: StarletteHTTPException):
        path = request.url.path
        if exc.status_code == 404 and request.method in ("GET", "HEAD") and not path.startswith("/api/"):
            target = (root / path.lstrip("/")).resolve()
            if target.is_file() and target.is_relative_to(root):
                return FileResponse(target)
            return FileResponse(root / "index.html")
        return await http_error_handler(request, exc)

    app.add_exception_handler(StarletteHTTPException, spa_or_json)
```

- **Call site:** at the end of `create_app()`, before `return app` [VERIFIED: backend/app/main.py:44-54; `register_handlers(app)` is line 49]. Tests build the app through `create_app()` [VERIFIED: backend/tests/api/conftest.py `TestClient(create_app())`], so a mount at module level would be invisible to them. Registering the same exception class again replaces the earlier handler; the probe confirmed the replacement takes effect.
- **Static dir:** the Containerfile sets `COPY --from=frontend /build/out ./static` and `ENV STATIC_DIR=/app/static ...` [VERIFIED: Containerfile lines 14-15]. For local runs the config has only `db_path()` today [VERIFIED: backend/app/config.py:16-18], so add `static_dir()` alongside it. Recommended default: `ROOT / "frontend" / "out"`, the directory `npm run build` already writes, so no copy step is needed. prior-impl used `ROOT / "backend" / "static"` (`prior-impl/backend/app/config.py:20-23`), and the root `.gitignore` already lists `backend/static/`, but that default needs a manual copy. This is a discretion item.
- **Directory absent:** return without registering anything, so backend-only runs and pytest behave exactly as they do today.
- **Tests (pytest):** set `STATIC_DIR` to a `tmp_path` containing `index.html` and `asset.txt` through `monkeypatch.setenv` before `create_app()`, as the existing `DB_PATH` fixture does. Assert:
  - `/` and `/x/y` return 200 with the index content, and `/asset.txt` returns that file.
  - `/api/nope` returns 404 with `error == "not_found"`, and `GET /api/portfolio/trade` returns 405.
  - `POST /nope` returns a 404 JSON body.
  - With `STATIC_DIR` pointing at a missing directory, `/` returns a 404 JSON body.

  Note that a developer's real `frontend/out` would change the existing tests' app once the default points there. In my scratch run with the export mounted, all existing tests still passed apart from the known flaky one.

### Pattern 2: Connection status state machine (UI-02)

EventSource behaviour measured in headless Chromium (Playwright 1.65.1) against a local Node SSE server:

| Event | readyState after `error` | Browser retries? | Scaffold dot |
|-------|--------------------------|------------------|--------------|
| Socket dropped mid-stream | 0 CONNECTING | yes; `open` again after about 1 s | yellow, then green (correct) |
| Backend process killed (connection refused) | 0 CONNECTING | yes, indefinitely | **yellow forever, never red** (sampled for 12 s) |
| HTTP 503 (non-200) | 2 CLOSED | **no**; still CLOSED 4 s after the server recovered | red, and **never green again without a reload** |
| Playwright `route.abort()` then `unroute` (TEST-09 style) | 0 CONNECTING | yes | yellow, then green 263 ms after unroute (correct) |

These results match the WHATWG spec [CITED: html.spec.whatwg.org/multipage/server-sent-events.html]:
- A network error leads to "reestablish the connection" (readyState goes to CONNECTING, `error` fires, then the reconnection time elapses).
- A status other than 200, or a Content-Type other than `text/event-stream`, leads to "fail the connection" (CLOSED), and "Once the user agent has failed the connection, it does not attempt to reconnect."

The reconnection delay comes from the server's `retry: 1000`.

Recommended logic. Keep it as a small pure function plus a hook.
- `open` sets `connected`.
- `error` with `readyState === CONNECTING` sets `reconnecting` and starts a single timer, e.g. 5 s. If no `open` arrives before it fires, set `disconnected` (red). The browser keeps retrying, and the next `open` sets green.
- `error` with `readyState === CLOSED` sets `disconnected`, then closes the source and creates a new `EventSource` after a delay, e.g. 2 s, repeating until it opens. The next `open` sets green.
- Cleanup: close the source and clear both timers on unmount.

A 503 from the stream is plausible in practice: the uvicorn graceful-shutdown window, or a reverse proxy in front of the app. During container restarts the browser sees connection refused, which is the CONNECTING case.

**Verify:**
- *Unit (vitest):* jsdom has no `EventSource` (`typeof window.EventSource` is `undefined`, checked this session). Stub `globalThis.EventSource` with a tiny fake class exposing `readyState`, `onopen`, `onerror` and `close`. Drive it with `vi.useFakeTimers()` and assert the status sequence. Simpler still, test the pure `nextStatus` function.
- *Manual / E2E (Phase 7):* the existing untracked `test/e2e/app.spec.ts` "SSE reconnects" test uses `route.abort()`.

### Pattern 3: Price flash, instant on and 500 ms fade out (UI-04)

**Root cause (measured):**
- `.flash-fade { transition: background-color 500ms ease-out; }` sits on the cell permanently [VERIFIED: frontend/app/globals.css:30-32]. So adding `.flash-up` (`rgb(63 185 80 / 0.35)`, lines 24-26) also *transitions in* over 500 ms.
- `useFlash` removes the class after `setTimeout(() => setFlash(""), 60)` [VERIFIED: frontend/components/Watchlist.tsx:20], so the colour only reaches about 0.04 before fading out.
- Sampled in Chromium: `+30ms bg=rgba(63, 185, 80, 0.04)`. The rAF peak over 10 s was 0.075.

**Fix (verified in Chromium on an isolated page):** give the flash classes `transition: none` and keep the 500 ms transition on the base class. Result: `peak@1frame=0.35 +0=0.35 +100=0.243 +250=0.11 +400=0.024 +550=0`. The scaffold CSS on the same harness measured 0 throughout.

```css
/* globals.css */
.flash-fade { transition: background-color 500ms ease-out; }
.flash-up   { background-color: rgb(63 185 80 / 0.35); transition: none; }
.flash-down { background-color: rgb(248 81 73 / 0.35); transition: none; }
```

```ts
// lib/flash.ts -- pure, unit-testable (agent-teams test pattern)
export function flashClass(prev: number | undefined, next: number | undefined): string {
  if (prev === undefined || next === undefined || prev === next) return "";
  return next > prev ? "flash-up" : "flash-down";
}
```

- Keep `useFlash`, call `flashClass`, and hold the class for a short time (e.g. 100 ms) before removing it. The removal triggers the 500 ms fade.
- At 2 Hz a new tick may restart the flash mid-fade. That is acceptable and does not flicker.
- Put `flash-fade` on the cell once. The scaffold's `${flash || "flash-fade"}` already adds it a second time when idle; harmless, but it should be tidied.
- **Trigger on a real price change only:** compare the previous and current `price` values on the client. Do **not** trigger from the payload's `direction`. Every event repeats every ticker, so an unchanged ticker keeps its last `direction` and would re-flash on every event (Pitfall 3).

### Pattern 4: Heatmap and P&L chart (UI-06, UI-07)

- **Treemap content:** Recharts clones a `content` element with the computed node props. When `content` is a valid element, it is passed through `React.cloneElement(content, nodeProps)` [VERIFIED: node_modules/recharts/es6/chart/Treemap.js:488-493]. Node props are the original datum spread together with `x, y, width, height, name, depth, index`, so custom fields such as `pnl` and `fill` reach the cell [VERIFIED: Treemap.js:115-123].
- **Sizing:** leaf values that are 0 or less, or not numbers, become 0 [VERIFIED: Treemap.js:111-113]. Use `size = market_value` (quantity × live price). The treemap normalises the areas, so area is proportional to portfolio weight.
- **Heatmap labels:** if a weight label is wanted, compute `weight = market_value / sum(market_value)` in `lib/portfolio.ts` and unit-test it.
- **Colour:** use the P&L % versus average cost, `(price - avg_cost) / avg_cost * 100`. The backend `pct_change` is the same quantity as a fraction (×100 for display). Green when it is 0 or more, red below 0, with alpha scaled by magnitude; the scaffold `pnlFill` does this.
- **Empty state:** render a "No positions yet." placeholder rather than an empty Treemap (the scaffold already does).
- **P&L chart:**
  - Feed it from `GET /api/portfolio/history`, refetched after each trade, after reset, and every 30 s.
  - Baseline: `<ReferenceLine y={10000} ifOverflow="extendDomain" />`. `IfOverflow = 'hidden' | 'visible' | 'discard' | 'extendDomain'` [VERIFIED: recharts/types/util/IfOverflow.d.ts:4]. Without it, an auto domain that does not include 10000 can hide the baseline.
  - Use `dot` (or `dot={data.length < 3}`) so a single snapshot is visible.
  - After a reset, the snapshot table is empty and reset records no snapshot (STATE.md Phase 3), so the chart stays empty until the next 30 s tick or trade. Show an empty-state text.
- **Main chart data source:** only client-accumulated SSE ticks. No backend price-history endpoint exists; the routers are health, portfolio, watchlist and stream [VERIFIED: backend/app/main.py:50-53]. It can share the per-ticker 120-point buffer. Storing `{t: timestamp, price}` instead of bare numbers would give a real time axis (optional).

### Anti-Patterns to Avoid
- **Catch-all GET route for the SPA:** breaks the 405 contract tests (measured).
- **`StaticFiles(html=True)` at `/`:** returns HTML 404s for `/api/*` (measured).
- **Triggering the flash from `direction`:** re-flashes unchanged tickers.
- **Treating `pct_change` as a percent:** it is a fraction.
- **Relying on EventSource's built-in retry alone:** it never retries after a non-200.
- **Using `next/image` with the default loader, rewrites in production, Server Actions or route handlers:** none of these work with `output: 'export'` (see State of the Art).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| SSE parsing and reconnection on network errors | fetch-stream parser | native `EventSource` (plus a small CLOSED re-create) | Handles `retry:`, keepalive comments and reconnect; PLAN.md mandates it |
| Treemap layout | custom squarify | Recharts `Treemap` | Already a dependency; supports custom `content` |
| Static file serving with ranges and ETags | manual `open()` responses | `FileResponse` | Starlette handles content-type, ETag and stat |
| Path traversal checks | string `startswith` | `Path.resolve()` + `is_relative_to(root)` | Handles `..` and symlinks |
| Currency formatting | manual string building | `toLocaleString("en-US", {style:"currency"})` | Already used in `lib/format.ts` |

## Runtime State Inventory

Not a rename or migration phase. One repository-state item still matters: `frontend/` is entirely untracked, and the root `.gitignore` line 17, `lib/`, ignores `frontend/lib/` (`git check-ignore -v frontend/lib/api.ts` printed `.gitignore:17:lib/`). Nothing else applies: no stored data, service config, OS registrations or secrets are touched by this phase.

## Common Pitfalls

### Pitfall 1: `frontend/lib/` is silently gitignored
**What goes wrong:** `git add frontend` skips `api.ts`, `types.ts`, `format.ts` and `usePrices.ts`, so a clean checkout or container build fails at import. The agent-teams commit 6c5bbb5 shipped components importing `@/lib/...` with zero lib files tracked.
**How to avoid:** anchor the Python template lines in the root `.gitignore` (`lib/` becomes `/lib/`, `lib64/` becomes `/lib64/`), or add `!frontend/lib/`. Both were verified in a scratch repo: `frontend/lib/api.ts` became visible to `git status`.
**Warning signs:** `git ls-files frontend/lib` is empty after committing.

### Pitfall 2: The scaffold flash passes its test but is invisible
**What goes wrong:** `__tests__/watchlist.test.tsx` asserts that the class is removed within 100 ms, which encodes the broken 60 ms hold. jsdom does not compute transitions.
**How to avoid:** unit-test class add and remove plus `flashClass`. Verify the visual peak once in a real browser: the Phase 7 E2E run, or a manual check that the background reaches alpha about 0.35.

### Pitfall 3: Every SSE event contains every ticker
**What goes wrong:** using `direction` or "event received" as the flash trigger flashes all ten rows on every event. Appending unchanged tickers adds flat duplicate points to their sparklines; that is acceptable and matches "accumulated from every SSE tick".
**How to avoid:** compare price values. Optionally append only when `timestamp` changes.

### Pitfall 4: EventSource is CLOSED after a non-200
**What goes wrong:** the dot stays red until reload (measured).
**How to avoid:** use the re-create logic in Pattern 2.

### Pitfall 5: The dev rewrite can stall the SSE stream behind gzip
**What goes wrong:** through `next dev` on port 3011 rewriting to the backend, a real Chromium page showed the 10 rows and a green dot, but AAPL stayed `--` for 28 s. `/api/stream/prices` came back with `content-encoding: gzip`.
- A Node client asking for gzip received 1 chunk in 4 s through the rewrite, against 9 chunks direct from the backend.
- With `Accept-Encoding: identity` the rewrite streamed 9 chunks at about 500 ms intervals.
**Why:** the dev server compresses the proxied response, and the compressor buffers small writes. This is [ASSUMED] as the mechanism; the symptom is measured.
**How to avoid:** candidate fixes, not verified:
- `compress: false` in the dev branch of `next.config.ts`. Next documents `compress` as gzip for `next start` or a custom server, so whether it affects `next dev` rewrites is unknown.
- The backend sends `Content-Encoding: identity` on the stream.

The executor must verify the chosen fix in a browser. This affects only local development, not the container, where FastAPI serves everything with no compression.
**Related dev-only issue:** opening the dev server via `127.0.0.1` blocks HMR unless `allowedDevOrigins` is set. Use `localhost`.

### Pitfall 6: Chat code inside the Phase 5 page
**What goes wrong:** the scaffold's `ChatPanel` calls `GET /api/chat`, which does not exist yet and returns 404 (seen in the browser console). UI-13 and UI-14 are Phase 6 scope.
**How to avoid:** do not render `ChatPanel` in Phase 5, and keep or drop the file until Phase 6. Reserve the grid column, or collapse it, so Phase 6 can add the panel.

### Pitfall 7: Breaking Phase 7 E2E and container expectations
**What to keep stable:** the untracked `test/e2e/app.spec.ts` relies on these selectors:
- test IDs `watch-<T>`, `cash`, `total-value`, `pos-<T>`, `heat-<T>` (with `data-fill` matching `rgba(63,185,80|248,81,73,`), `pnl-chart` (with `data-points`), `trade-message`;
- `status-dot` with `title` set to `connected`;
- labels `trade ticker`, `trade quantity`, `add ticker`, `remove <T>`;
- buttons `Buy`, `Sell`, `Add`, `Reset portfolio`.

Keep them, or update the spec in Phase 7.
**Container build needs:**
- `frontend/package-lock.json` must be committed (DEPLOY-05). It already contains the Linux binaries `npm ci` needs in `node:22-slim`: `@next/swc-linux-x64-gnu`, `@tailwindcss/oxide-linux-x64-gnu`, `lightningcss-linux-x64-gnu` and `@rolldown/binding-linux-x64-gnu` (grep of the lockfile).
- The build output must stay at `frontend/out`, because the Containerfile copies `/build/out`.
- `next/font/google` downloads fonts at build time ("CSS and font files are downloaded at build time and self-hosted", `node_modules/next/dist/docs/01-app/03-api-reference/02-components/font.md:13`), so the image build needs network access.

The local Node version is v24.18.0 and the container uses 22; the build was not run on 22 locally.

### Pitfall 8: Files to commit vs drop
**Commit:** `app/`, `components/`, `lib/`, `__tests__/`, `package.json`, `package-lock.json`, `next.config.ts`, `tsconfig.json`, `eslint.config.mjs`, `vitest.config.*`, `vitest.setup.ts`, `.gitignore`.
- Commit `AGENTS.md` as well. Its own text says `next dev` rewrites it, and committing it keeps the tree clean.
- Keep `app/favicon.ico`.

**Already ignored** by `frontend/.gitignore`: `.next/`, `out/`, `node_modules`, `*.tsbuildinfo`, `next-env.d.ts`.

**Drop:** `public/file.svg`, `globe.svg`, `next.svg`, `vercel.svg`, `window.svg`. A grep of `app/`, `components/` and `lib/` found no references, but they are copied into `out/`.

**Replace:** the create-next-app `README.md` with a concise local-dev note.

**Other:**
- Rename `vitest.config.ts` to `vitest.config.mts` to silence vitest's "ESM syntax in a file loaded as CommonJS" warning; the agent-teams branch did this.
- Stage by explicit path, because the repo-root `NUL` file can break `git add -A` (STATE.md blocker).

## Code Examples

### Connection status hook (sketch; exact delays are discretion)
```ts
// lib/usePrices.ts -- extends the scaffold; readyState semantics verified above
const DOWN_AFTER_MS = 5000;
const REOPEN_MS = 2000;

useEffect(() => {
  let es: EventSource;
  let downTimer: ReturnType<typeof setTimeout> | undefined;
  let reopenTimer: ReturnType<typeof setTimeout> | undefined;
  const open = () => {
    es = new EventSource("/api/stream/prices");
    es.onopen = () => { clearTimeout(downTimer); setStatus("connected"); };
    es.onerror = () => {
      if (es.readyState === EventSource.CLOSED) {
        setStatus("disconnected");
        es.close();
        reopenTimer = setTimeout(open, REOPEN_MS);
      } else {
        setStatus("reconnecting");
        clearTimeout(downTimer);
        downTimer = setTimeout(() => setStatus("disconnected"), DOWN_AFTER_MS);
      }
    };
    es.onmessage = onMessage;
  };
  open();
  return () => { es.close(); clearTimeout(downTimer); clearTimeout(reopenTimer); };
}, []);
```

### Portfolio math module (TEST-03 target)
```ts
// lib/portfolio.ts -- pure; field names match GET /api/portfolio
export interface Holding { ticker: string; quantity: number; avg_cost: number; current_price: number }

export function positionView(p: Holding, live?: number) {
  const price = live ?? p.current_price;
  const market_value = p.quantity * price;
  return { ...p, current_price: price, market_value,
           unrealized_pnl: market_value - p.quantity * p.avg_cost,
           pnl_percent: (price / p.avg_cost - 1) * 100 };
}
export const totalValue = (cash: number, views: { market_value: number }[]) =>
  cash + views.reduce((s, v) => s + v.market_value, 0);
export const weights = (views: { ticker: string; market_value: number }[]) => {
  const sum = views.reduce((s, v) => s + v.market_value, 0);
  return views.map((v) => ({ ticker: v.ticker, weight: sum ? v.market_value / sum : 0 }));
};
```

## State of the Art

| Old Approach | Current Approach | Impact |
|--------------|------------------|--------|
| Tailwind v3 `tailwind.config.js` | Tailwind v4 `@import "tailwindcss"` + `@theme` in CSS | The scaffold already uses v4 tokens |
| `ResponsiveContainer` wrapper only | Recharts 3 also has a `responsive` prop | Optional simplification |
| `next export` command | `output: 'export'` in next.config | Already used |

**Unsupported with static export** [CITED: node_modules/next/dist/docs/01-app/02-guides/static-exports.md:278-296]:
- dynamic routes without `generateStaticParams`, and route handlers that rely on Request
- cookies, rewrites, redirects, headers, proxy
- ISR, image optimisation with the default loader, draft mode, Server Actions, intercepting routes

The scaffold applies rewrites only when `NODE_ENV === "development"`, which is the right way to combine them with export. Client-only code such as EventSource runs inside `"use client"` components in `useEffect`, so it never executes during prerender (the build succeeded).

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | The dev-rewrite SSE stall comes from gzip buffering in the Next dev server | Pitfall 5 | The chosen fix may not work; local dev shows no prices (the container is unaffected) |
| A2 | `compress: false` or a backend `Content-Encoding: identity` header fixes the dev stall | Pitfall 5 | Needs a browser check during the README/local-dev task |
| A3 | A 5 s "reconnecting to red" threshold and a 2 s re-create delay are appropriate | Pattern 2 | UX tuning only |
| A4 | The scaffold build also works on Node 22 (only Node 24 was run locally) | Pitfall 7 | Container build failure, caught in Phase 7 |
| A5 | The tablet layout (about 1024 px) is usable with the 3-column grid minus chat | UI-12 | Needs a manual or screenshot check |
| A6 | The `@tailwindcss/postcss` route would also build (scratch attempt failed for an environmental reason) | Alternatives | Only matters if the planner switches routes |

## Open Questions

1. **Which fix for the dev-proxy SSE stall?**
   - What we know: through the rewrite with gzip there were no live prices in the browser; with identity encoding it streams.
   - Recommendation: a small task with a browser check, tied to the local-dev README note.
2. **Static dir default for local runs: `frontend/out` or `backend/static`?**
   - Recommendation: `frontend/out`, since there is no copy step. The container always sets `STATIC_DIR`.
3. **Keep `ChatPanel.tsx` in the tree during Phase 5?**
   - Recommendation: don't render it; leave committing it to Phase 6.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Node / npm | frontend build and tests | yes | v24.18.0 / 11.16.0 | Container uses Node 22 |
| frontend node_modules | build and tests | yes (installed, 370 entries) | — | `npm ci` |
| uv + Python 3.12 | backend tests | yes | — | — |
| Playwright + Chromium | manual browser verification (not phase-gated) | yes (`test/node_modules`, Playwright 1.65.1; `ms-playwright/chromium-1255`) | 1.65.1 | Manual browser |
| Network at build (Google Fonts) | `next build` | yes (build succeeded) | — | Swap to `next/font/local` |

Missing dependencies: none.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework (frontend) | vitest 5.1.1 + jsdom 31 + @testing-library/react 16.3.3 + jest-dom 7 (`@testing-library/jest-dom/vitest`) |
| Config file | `frontend/vitest.config.ts` (`environment: "jsdom"`, `globals: true`, alias `@` to the project root); rename to `.mts` |
| Framework (backend) | pytest via `uv run --extra dev pytest` (344 tests, about 14 s) |
| Quick run command | `cd frontend && npm test` (about 10 s) |
| Full suite command | `cd frontend && npm test && npm run lint && npm run build`, then `cd backend && uv run --extra dev pytest -q && uv run --extra dev ruff check app/ tests/` |

jsdom facts (checked this session): `EventSource`, `ResizeObserver` and `Element.prototype.animate` are all undefined. So stub EventSource; test charts through pure data functions or with explicit `width`/`height` (as the agent-teams Treemap test does), not through `ResponsiveContainer`; and do not assert computed transition colours.

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| UI-01 | `/`, deep path return index; `/api/nope` 404 JSON; 405 preserved; absent dir is a no-op | pytest | `uv run --extra dev pytest tests/api/test_frontend.py -q` | No (Wave 0) |
| UI-02 | status sequence: open to connected; CONNECTING error to reconnecting, then disconnected after timeout; CLOSED to disconnected, re-create, connected | vitest (fake EventSource, fake timers) | `npx vitest run __tests__/status.test.ts` | No |
| UI-03 | series cap 120, newest last | vitest | `npx vitest run __tests__/prices.test.ts` | Covered in `watchlist.test.tsx` |
| UI-04 / TEST-03 | `flashClass` up/down/none; row gains `flash-up`/`flash-down` on a change, none on an equal price, cleared after the hold | vitest + RTL | `npx vitest run __tests__/flash.test.tsx` | Partial (rewrite) |
| UI-06 / TEST-03 | `positionView` P&L and %, loss case, `weights` sum to 1, `pnlFill` green/red | vitest | `npx vitest run __tests__/portfolio.test.ts` | Partial |
| UI-07 | history to chart points; baseline 10000 present | vitest (pure mapper) or manual | `npx vitest run` | No |
| UI-11 | label renders only when `marketClosed` is true | vitest + RTL (Header) | `npx vitest run __tests__/header.test.tsx` | No |
| UI-05, 08, 09, 10, 12 | click-to-chart, table, trade, reset, theme | manual browser check now; E2E in Phase 7 | `npm run build`, then a manual check at `http://localhost:8000` | Existing untracked e2e spec |

### Sampling Rate
- **Per task commit:** `cd frontend && npm test` (plus `uv run --extra dev pytest -q` for backend tasks).
- **Per wave merge:** the full suite command above.
- **Phase gate:** the full suite green, plus one manual browser pass on `uv run uvicorn app.main:app --port 8000` serving `frontend/out` (flash visible, dot red when the backend is stopped and green after a restart).

### Wave 0 Gaps
- [ ] Root `.gitignore`: anchor `lib/` so `frontend/lib` is tracked; commit the scaffold baseline by explicit paths.
- [ ] `backend/tests/api/test_frontend.py`: static-serving tests with a `STATIC_DIR` tmp fixture.
- [ ] `frontend/__tests__/flash.test.tsx`, `portfolio.test.ts`, `status.test.ts` (split from `watchlist.test.tsx`).
- [ ] `frontend/vitest.config.mts` rename.

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Single user by design |
| V3 Session Management | no | No sessions |
| V4 Access Control | no | No auth |
| V5 Input Validation | yes | Server-side validation already exists (`normalize_ticker`, `normalize_quantity`); the client only displays `detail` as React text |
| V12 Files and Resources | yes | Static handler: `Path.resolve()` + `is_relative_to(root)`; GET/HEAD only |
| V14 Configuration | yes | No secrets in the frontend bundle; same-origin `/api` only |

### Known Threat Patterns

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Path traversal via the SPA fallback (`/../../etc/passwd`) | Information disclosure | Resolve and check containment; the probe returned `index.html`, not the file |
| XSS through error `detail` or ticker text | Tampering | React escapes text; never use `dangerouslySetInnerHTML` |
| Fallback swallowing API errors (HTML returned for `/api/*`) | Repudiation/integrity of the contract | Never serve HTML for `/api/` paths; delegate to the JSON handler (tested) |
| Over-broad static root (serving `backend/` or the repo) | Information disclosure | `STATIC_DIR` points only at the export directory |

## Sources

### Primary (HIGH confidence, read or run this session)
- Backend source: `backend/app/main.py`, `errors.py`, `config.py`, `market/stream.py`, `market/models.py`, `market/cache.py`, `services/portfolio.py`, `services/watchlist.py`, `services/reset.py`, `routes/*.py`, `tests/api/conftest.py`, `tests/api/test_errors.py`.
- Frontend scaffold: all files under `frontend/app`, `components`, `lib`, `__tests__`, plus configs.
- Command output: `npm test`, `npm run lint`, `npx tsc --noEmit`, `npm run build`, `uv run --extra dev pytest -q` (344 passed), ruff.
- Scratch-copy pytest runs for the static-serving variants; Chromium probes for EventSource, flash, dot states, the dev rewrite and performance.
- Next bundled docs: `node_modules/next/dist/docs/01-app/02-guides/static-exports.md`, `01-getting-started/11-css.md`, `03-api-reference/02-components/font.md`, `05-config/01-next-config-js/compress.md`.
- Recharts 3.11.0 source and types: `es6/chart/Treemap.js`, `types/chart/Treemap.d.ts`, `types/util/types.d.ts`, `types/util/IfOverflow.d.ts`.
- Starlette 0.52.1 `StaticFiles` source (via `inspect.getsource`).
- `@tailwindcss/turbopack` README in node_modules.
- npm registry (`npm view`), gsd package-legitimacy seam.

### Secondary
- [CITED] WHATWG HTML spec, server-sent events: https://html.spec.whatwg.org/multipage/server-sent-events.html (reestablish vs fail the connection).
- [CITED] MDN EventSource: https://developer.mozilla.org/en-US/docs/Web/API/EventSource (readyState constants).

### Tertiary
- None. Context7 was not available (unauthenticated) and was not used.

## Metadata

**Confidence breakdown:**
- Repo state and scaffold audit: HIGH. Every claim was measured (commands, browser probes).
- Backend contract: HIGH. Read from code and confirmed with TestClient.
- Static serving pattern: HIGH. Three variants were run against the real suite.
- EventSource behaviour: HIGH. Measured in Chromium and matched to the spec.
- Library choices: MEDIUM. Installed docs and the registry only; versions are already locked.
- Dev-proxy fix: LOW. The symptom is measured, the fix is assumed.

**Research date:** 2026-11-20
**Valid until:** 2026-12-20 (the stack is pinned; re-check if `next` or `recharts` is bumped)
