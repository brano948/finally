# Phase 5: Trading Terminal Frontend - Pattern Map

**Mapped:** 2026-11-20
**Files analyzed:** 27 (new or modified)
**Analogs found:** 26 / 27

Note on tracking: `frontend/` is entirely untracked and root `.gitignore` line 17 (`lib/`) ignores `frontend/lib/`. Analogs under `frontend/` are read from the filesystem, not `git ls-files`. Backend analogs (`backend/app/*`, `backend/tests/*`) are tracked. Stale `backend/app/routes/__pycache__` entries were ignored. Phase 7 items (`Containerfile`, `scripts/`, `test/e2e/`, `test/*`) are out of scope; `test/e2e/app.spec.ts` selectors are constraints only.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match |
|---|---|---|---|---|
| `.gitignore` (root, anchor `/lib/`, `/lib64/`) | config | n/a | itself, lines 10-25 | exact |
| `backend/app/frontend.py` (new, `mount_frontend`) | middleware (exception handler) | request-response | `backend/app/errors.py` | role-match |
| `backend/app/config.py` (add `static_dir()`) | config | n/a | `backend/app/config.py` `db_path()` | exact |
| `backend/app/main.py` (call `mount_frontend`) | app factory | request-response | `backend/app/main.py` `create_app` | exact |
| `backend/tests/api/test_frontend.py` (new) | test | request-response | `backend/tests/api/conftest.py` + `test_errors.py` | role-match |
| `frontend/app/globals.css` | config (styles) | n/a | scaffold itself | exact |
| `frontend/lib/flash.ts` (new, `flashClass`) | utility | transform | `frontend/lib/format.ts` (pure fns) | role-match |
| `frontend/lib/portfolio.ts` (new, pure math) | utility | transform | `frontend/lib/format.ts` `liveTotal` | exact |
| `frontend/lib/usePrices.ts` | hook | event-driven (SSE) | scaffold itself | exact |
| `frontend/lib/types.ts` | model | n/a | scaffold itself | exact |
| `frontend/lib/api.ts` | service | request-response | scaffold itself (not read; keep, only add `detail` handling if needed) | exact |
| `frontend/lib/format.ts` | utility | transform | scaffold itself | exact |
| `frontend/app/page.tsx` | component (state wiring) | request-response + streaming | scaffold itself | exact |
| `frontend/app/layout.tsx` | component | n/a | scaffold itself | exact |
| `frontend/components/Header.tsx` | component | streaming | scaffold itself | exact |
| `frontend/components/Watchlist.tsx` | component | streaming | scaffold itself | exact |
| `frontend/components/Sparkline.tsx` | component | streaming | scaffold itself | exact |
| `frontend/components/MainChart.tsx` | component | streaming | `Sparkline.tsx` / `PnlChart.tsx` | role-match |
| `frontend/components/Heatmap.tsx` | component | transform | scaffold itself | exact |
| `frontend/components/PnlChart.tsx` | component | request-response | scaffold itself | exact |
| `frontend/components/PositionsTable.tsx` | component | transform | `Watchlist.tsx` table markup | role-match |
| `frontend/components/TradeBar.tsx` | component | request-response | `Watchlist.tsx` add form | role-match |
| `frontend/components/Panel.tsx` | component | n/a | scaffold itself | exact |
| `frontend/components/ChatPanel.tsx` | component | n/a | Phase 6; do not render or touch | n/a |
| `frontend/__tests__/flash.test.tsx`, `portfolio.test.ts`, `status.test.ts`, `header.test.tsx` (new) | test | n/a | `frontend/__tests__/watchlist.test.tsx` | exact |
| `frontend/vitest.config.ts` -> `.mts` | config | n/a | itself | exact |
| `frontend/next.config.ts` (dev SSE gzip fix, optional) | config | n/a | itself (not re-read) | exact |
| `frontend/public/*.svg`, `README.md` | cleanup | n/a | none | no analog |

## Pattern Assignments

### `backend/app/frontend.py` (exception handler, request-response)

**Analog:** `backend/app/errors.py` (module style, handler signature, delegating target)

Module docstring plus short async handlers with `request, exc` signature; delegate target is `http_error_handler` (lines 45-48):
```python
from starlette.exceptions import HTTPException as StarletteHTTPException

async def http_error_handler(request, exc: StarletteHTTPException) -> JSONResponse:
    """Give framework 404 and 405 responses the contract body."""
    code = {404: "not_found", 405: "method_not_allowed"}.get(exc.status_code, "http_error")
    return JSONResponse({"error": code, "detail": exc.detail}, exc.status_code)
```
Registration style (lines 57-62): `app.add_exception_handler(StarletteHTTPException, http_error_handler)`. Re-registering the same class replaces it, so `mount_frontend` must run AFTER `register_handlers(app)`.

Core shape: copy the Pattern 1 snippet in 05-RESEARCH.md lines 255-280 (`mount_frontend(app, root)`; return early if `root/"index.html"` is missing; 404 + GET/HEAD + not `/api/` -> `FileResponse(target)` if `is_file()` and `is_relative_to(root)`, else `index.html`; otherwise `await http_error_handler(request, exc)`). Do not use a catch-all route or `StaticFiles` (breaks the 405 contract tests). Keep functions short.

### `backend/app/config.py` (add `static_dir`)

**Analog:** `db_path()` (lines 16-18):
```python
def db_path() -> Path:
    """SQLite file location: DB_PATH env var, else <root>/db/finally.db."""
    return Path(os.environ.get("DB_PATH", ROOT / "db" / "finally.db"))
```
Add `static_dir()` the same way: `Path(os.environ.get("STATIC_DIR", ROOT / "frontend" / "out"))`, one-line docstring. Read at call time (inside `create_app`) so tests can monkeypatch.

### `backend/app/main.py` (wire it)

**Analog:** `create_app` lines 44-54. Import style: `from app.config import db_path` (line 9), `from app.errors import register_handlers` (line 11). Add `from app.frontend import mount_frontend` and `from app.config import db_path, static_dir`, and call `mount_frontend(app, static_dir())` as the last statement before `return app`, after `app.include_router(create_stream_router(...))` (line 53). The module-level `app = create_app()` (line 57) means a developer `frontend/out` will be live in dev; tests build via `create_app()` so they see it too.

### `backend/tests/api/test_frontend.py` (test, request-response)

**Analog:** `backend/tests/api/conftest.py` lines 18-22 (fixture sets env via monkeypatch before `create_app()`):
```python
@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    with TestClient(create_app()) as c:
        yield c
```
Plus `backend/tests/api/test_errors.py` lines 11-26 for assertion style (`body["error"] == "not_found"`, `"detail" in body`; 405 on `GET /api/portfolio/trade` with `method_not_allowed`). Write a local fixture that creates `tmp_path/"static"` with `index.html` and `asset.txt`, `monkeypatch.setenv("STATIC_DIR", ...)` and `DB_PATH`, then yields `TestClient(create_app())`. Cases: `/` and `/x/y` return index, `/asset.txt` returns the file, `/api/nope` 404 JSON, `GET /api/portfolio/trade` 405 JSON, `POST /nope` 404 JSON, missing `STATIC_DIR` -> `/` 404 JSON, traversal path returns index not a file. Global autouse fixture `no_massive_key` in `backend/tests/conftest.py` already applies. Existing `client`/`frozen_client` fixtures should also set `STATIC_DIR` to a missing path so a real `frontend/out` cannot change them (add `monkeypatch.setenv("STATIC_DIR", str(tmp_path / "none"))` in `backend/tests/api/conftest.py`).

### `frontend/app/globals.css` (flash fix)

**Analog:** scaffold lines 24-32. Replace with the Pattern 3 block: `.flash-fade { transition: background-color 500ms ease-out; }`, `.flash-up`/`.flash-down` get `transition: none` in addition to the existing colours. Keep the `@theme` tokens (lines 3-16) unchanged. Add reduced-motion rule and `tabular-nums` per UI-SPEC delta 1.

### `frontend/lib/flash.ts` and `frontend/lib/portfolio.ts` (pure utilities)

**Analog:** `frontend/lib/format.ts` (named pure exports, no default export, short JSDoc):
```ts
/** Live total value: cash plus positions valued at the latest streamed prices. */
export function liveTotal(cash: number, positions: {...}[], prices: Record<string, { price: number }>): number {
```
Use the code in 05-RESEARCH.md ("flashClass", lines 339-344; "Portfolio math module", lines 487-503). `portfolio.ts` takes over the inline position recompute currently in `page.tsx` lines 41-51 (`positionView`); `liveTotal` can stay in `format.ts` or move. `pct_change` from the backend is a fraction; the client-side view keeps a percent `pnl_percent` field only as a derived UI value (document it).

### `frontend/lib/usePrices.ts` (hook, SSE event-driven)

**Analog:** scaffold lines 16-43; extend in place. Keep `Status`, `MAX_POINTS`, `appendPoint` exports (tests import them). Replace lines 22-40 effect with the research "Connection status hook" (lines 460-482): `DOWN_AFTER_MS = 5000`, `REOPEN_MS = 2000`, `open()` recreates `EventSource` after CLOSED, cleanup closes and clears both timers. Keep `es.onmessage` body (lines 27-38: `setPrices(data.prices)`, `setMarketClosed(data.market_closed)`, `setHistory` with `appendPoint`). Extract a pure `nextStatus` helper for `status.test.ts`. `"use client"` header stays.

### `frontend/lib/types.ts` (model)

**Analog:** scaffold lines 1-34. Changes: `Price` add `timestamp`, `change`, `change_percent`; `Position` replace `pnl_percent` with `pct_change` (fraction); `WatchItem` add nullable `price, previous_price, timestamp, daily_change_percent, direction`. `Portfolio`, `Snapshot` and chat types stay as is.

### `frontend/components/Watchlist.tsx` (component, streaming)

**Analog:** scaffold lines 9-66. `useFlash` (lines 10-24) becomes: compute `flashClass(last.current, price)` instead of the inline ternary, hold 100 ms (line 20: `60` -> `100`). Fix line 43 `className={`flash-fade ... ${flash || "flash-fade"}`}` to `flash-fade ... ${flash}`. Keep selectors: `data-testid={`watch-${ticker}`}` (line 38), `aria-label={`remove ${ticker}`}` (line 54), `aria-label="add ticker"` (line 105), button text `Add` (line 111). Add error line under the form (add form pattern at lines 95-112) and select-first-remaining on removing selected (logic goes in `page.tsx` `removeTicker`).

### `frontend/app/page.tsx` (state wiring)

**Analog:** scaffold itself. Reuse `refresh` (lines 26-31, parallel `api.watchlist/portfolio/history`), 30 s history interval (lines 33-39, keep the `set-state-in-effect` eslint disable comment), `trade` returning error string or null (lines 54-62), `reset` (78-82). Changes: delete the `ChatPanel` import (line 4) and render (line 112); grid line 93 becomes two columns `grid-cols-[minmax(320px,1fr)_2fr]` with a stack under 1024 px; swap inline position math (41-51) for `positionView`; show `--` before first load and a load-failure banner; `addTicker` catch (68-70) must surface the server `detail` instead of swallowing it. Also refetch history after trade/reset (already via `refresh`).

### `frontend/components/Heatmap.tsx` / `PnlChart.tsx` / `Header.tsx` / `TradeBar.tsx` / `PositionsTable.tsx` / `MainChart.tsx` / `Panel.tsx`

Apply the UI-SPEC "Scaffold Deltas" list (items 6-12) in place; each file is its own analog.
- `Heatmap.tsx`: keep `pnlFill` export (tests import it; lines 8-12), change alpha to `0.20 + 0.40 * strength`; keep `data-testid={`heat-${name}`}` and `data-fill` (line 27); text size 12 (line 30, currently 13); `size` stays `market_value` (line 42, with floor); `pnl` now from `pct_change * 100` or the derived value.
- `PnlChart.tsx`: line 19 becomes `<ReferenceLine y={10000} ifOverflow="extendDomain" .../>`; line 21 `dot={data.length < 3}`; keep container `data-testid="pnl-chart" data-points={data.length}` (line 14); add empty state.
- `Header.tsx`: keep `data-testid` `total-value` (22), `cash` (26), `status-dot` with `title={props.status}` (34), button text `Reset portfolio` (31), `market closed` rendered only when `props.marketClosed` (28).
- `MainChart.tsx`, `PositionsTable.tsx`, `TradeBar.tsx`: not re-read here; executor must keep `pos-<T>`, `positions`, `main-chart`, `trade-message`, labels `trade ticker`, `trade quantity`, buttons `Buy`, `Sell`. Reuse the add-form markup in `Watchlist.tsx` lines 95-112 for the TradeBar form styling (`border-line bg-bg`, `bg-submit` button).

### `frontend/__tests__/*.test.ts(x)` (tests)

**Analog:** `frontend/__tests__/watchlist.test.tsx`.
Imports and structure (lines 1-7, 20-21):
```tsx
import { act, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { Watchlist } from "@/components/Watchlist";
...
beforeEach(() => vi.useFakeTimers());
afterEach(() => vi.useRealTimers());
```
Price factory (lines 9-11) and render helper `view(p)` (13-18) get reused; add `timestamp`, `change`, `change_percent` to the factory once `Price` changes. Flash test (lines 23-32) must change `advanceTimersByTime(100)` to a value past the new hold plus assert `flash-up` still present at t=0. Split the file: flash tests to `flash.test.tsx`, math (`liveTotal`, `pnlFill`, `positionView`, `weights`) to `portfolio.test.ts`, `appendPoint` cap test (45-50) to `prices` or keep. Status test: stub `globalThis.EventSource` with a fake class (jsdom has none), fake timers. Header test renders `<Header ... marketClosed />` and asserts label presence/absence. Charts are not rendered through `ResponsiveContainer` in jsdom (no `ResizeObserver`); test pure functions.

### `frontend/vitest.config.ts` -> `vitest.config.mts`

**Analog:** itself (lines 1-9). Rename only; content unchanged (alias `"@"` to project root, `jsdom`, `setupFiles: ["./vitest.setup.ts"]`, `globals: true`).

### `.gitignore` (root)

**Analog:** lines 17-18 (`lib/`, `lib64/` under the Python template). Anchor to `/lib/` and `/lib64/` (verified in research to expose `frontend/lib/`). Commit scaffold baseline by explicit path (repo-root `NUL` file breaks `git add -A`).

## Shared Patterns

### Error contract (frontend consumption)
**Source:** `backend/app/errors.py` lines 12-23 and 45-54; every error body is `{"error", "detail"}`. Frontend `api.ts` throws `Error(body.detail ?? body.error)`; components display `message` as plain React text (no `dangerouslySetInnerHTML`). Codes to handle as plain text: includes `invalid_request`, `market_unavailable`, `chat_unavailable`.

### Pure function plus component test split
**Source:** `frontend/lib/format.ts` + `frontend/__tests__/watchlist.test.tsx`. Put logic in `lib/*.ts` pure functions, test them directly; use RTL only for class toggling and label presence.

### Test hooks (do not rename)
**Source:** UI-SPEC lines 334-338: test IDs `watch-<T>`, `cash`, `total-value`, `pos-<T>`, `positions`, `heat-<T>` (+`data-fill`), `pnl-chart` (+`data-points`), `main-chart`, `trade-message`, `status-dot` (`title` = status); labels `trade ticker`, `trade quantity`, `add ticker`, `remove <T>`; buttons `Buy`, `Sell`, `Add`, `Reset portfolio`.

### Style tokens
**Source:** `frontend/app/globals.css` lines 3-16 (`bg-bg`, `bg-panel`, `border-line`, `text-muted`, `text-up`, `text-down`, `text-accent`, `bg-primary`, `bg-submit`). Use tokens, not raw hex, in classNames (charts use raw hex in props today, e.g. `#ecad0a`, `#8b949e`).

### Python conventions
`uv run --extra dev pytest -q`, `uv run --extra dev ruff check app/ tests/`; short docstrings, short functions, no emojis.

## No Analog Found

| File | Role | Reason |
|---|---|---|
| `frontend/public/*.svg`, `frontend/README.md` | cleanup | Delete boilerplate svgs; replace README with a concise local-dev note |
| Dev SSE gzip fix in `frontend/next.config.ts` | config | Unverified (A1/A2); no analog, verify in a browser |

## Metadata

**Analog search scope:** `backend/app`, `backend/tests`, `frontend/{app,components,lib,__tests__}`, root `.gitignore`
**Files read:** about 20 (not read: `api.ts`, `MainChart.tsx`, `PositionsTable.tsx`, `TradeBar.tsx`, `Panel.tsx`, `layout.tsx`, `next.config.ts`; the executor must read them before editing)
**Pattern extraction date:** 2026-11-20
