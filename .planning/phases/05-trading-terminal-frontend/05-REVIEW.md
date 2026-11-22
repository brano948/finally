---
phase: 05-trading-terminal-frontend
reviewed: 2026-11-22T00:00:00Z
depth: standard
files_reviewed: 19
files_reviewed_list:
  - backend/app/config.py
  - backend/app/frontend.py
  - backend/app/main.py
  - backend/tests/api/conftest.py
  - backend/tests/api/test_frontend.py
  - frontend/__tests__/chart.test.ts
  - frontend/__tests__/heatmap.test.ts
  - frontend/__tests__/layout.test.tsx
  - frontend/__tests__/portfolio.test.ts
  - frontend/__tests__/positions.test.ts
  - frontend/app/layout.tsx
  - frontend/app/page.tsx
  - frontend/components/MainChart.tsx
  - frontend/components/Panel.tsx
  - frontend/components/PositionsTable.tsx
  - frontend/lib/chart.ts
  - frontend/lib/positions.ts
  - frontend/lib/types.ts
  - frontend/next.config.ts
findings:
  critical: 0
  warning: 4
  info: 6
  total: 10
  necessity: 0
status: issues_found
---

# Phase 5: Code Review Report

**Reviewed:** 2026-11-22
**Depth:** standard
**Files Reviewed:** 19
**Status:** issues_found

## Summary

Scope was limited to the 19 listed files. The necessity reference was not loaded, so no necessity findings are reported (`necessity: 0`).

The path-traversal guard in `backend/app/frontend.py` holds. I probed it against a live app with these paths: `/%2e%2e/secret.txt`, `/..%2fsecret.txt`, `/%5c..%5csecret.txt`, `/C:/Windows/win.ini` and a UNC-style path. Each returned the index page, never the secret. The server receives `/../secret.txt` for the encoded case, so the existing test does exercise the guard. Error bodies for unexpected failures are generic (`unexpected server error`), so there is no stack-trace leakage. One malformed path does crash the handler (WR-01).

Verification: `pytest tests/api/test_frontend.py` gave 11 passed, `vitest run` gave 75 passed, and `tsc --noEmit` and `eslint` on the scoped files both exit 0. No emojis were found in scoped source.

There are no Critical findings. Four Warnings are verified: one backend 500 on a crafted URL, and three frontend error-handling gaps in `page.tsx`.

## Warnings

### WR-01: NUL byte in a request path crashes the static fallback with a 500

**File:** `backend/app/frontend.py:28`
**Issue:** `page_for` calls `Path.resolve()` on the raw request path. A path containing a NUL byte raises `ValueError: stat: embedded null character in path`. The exception is raised inside the 404 handler, so it falls through to the generic handler and the client gets a 500 plus a logged traceback.
**Scenario:** `GET /%00` returned `500 {"error":"internal_error",...}` in my probe. Any scanner hitting `/%00` or `/foo%00.js` gets 500s and fills the log with `logger.exception` traces. A unit test asserting "unknown non-API GET returns the index" is violated for this input.
**Fix:**
```python
def page_for(path: str) -> Path:
    if "\x00" in path:
        return index
    candidate = (root / path.lstrip("/")).resolve()
    ...
```

### WR-02: A failed watchlist load is silent and looks like an empty watchlist

**File:** `frontend/app/page.tsx:32-38`
**Issue:** `refresh` only sets `loadError` from the portfolio request (`p.status === "rejected"`). If `api.watchlist()` rejects, `tickers` stays `[]`, `watchLoading` becomes false, and no banner is shown. The Watchlist panel renders its empty state.
**Scenario:** `/api/watchlist` returns a 500 or times out while `/api/portfolio` succeeds. The user sees an empty watchlist with no error and no Retry, and may add tickers on top of what they believe is empty.
**Fix:** `setLoadError(p.status === "rejected" || w.status === "rejected")`.

### WR-03: A failed reset shows the wrong error and Retry does not retry the reset

**File:** `frontend/app/page.tsx:89-91` (banner at line 106)
**Issue:** The `reset` catch block calls `setLoadError(true)`. The only visible effect is the `LoadBanner` text "Could not load your portfolio." Its Retry button is wired to `refresh`, not `reset`.
**Scenario:** `POST /api/portfolio/reset` fails. The user is told the portfolio could not be loaded, although it loaded fine. Clicking Retry reloads the unreset data, the banner clears, and the user never learns the reset did not happen. Positions and chat history remain.
**Fix:** Surface a reset-specific message, for example a `resetError` state rendered in the Header or a banner with its own text and a retry that calls `reset`.

### WR-04: `Home` is a 110-line component that mixes data loading, four mutations and layout

**File:** `frontend/app/page.tsx:19-130`
**Issue:** The project rules require short functions. `Home` holds eight state hooks, a polling effect, four async handlers with duplicated try/catch-return-message blocks (lines 52-79), and the full layout. This is also how WR-02 and WR-03 went unnoticed, since loading and error state are scattered.
**Scenario:** The next change, such as adding chat state, extends the same function. The duplicated `catch (e) { return (e as Error).message; }` blocks each need the same fix.
**Fix:** Move the load and mutation logic into a `useDashboard()` hook (for example `lib/useDashboard.ts`), with a small `guarded(fn)` helper that returns the error message. Leave `Home` as layout only.

## Info

### IN-01: Empty catch swallows polling errors

**File:** `frontend/app/page.tsx:45`
**Issue:** `.catch(() => {})` hides every history poll failure. The P&L chart silently goes stale with no indication.
**Fix:** Route it through the same error state as `refresh`, or at minimum log it.

### IN-02: Position rows are mouse-only

**File:** `frontend/components/PositionsTable.tsx:47-52`
**Issue:** `onClick` on a `<tr>` has no `tabIndex`, `role`, or key handler. Keyboard users cannot select a position's ticker for the main chart.
**Fix:** Put a `<button>` in the ticker cell that calls `onSelect`, and keep the row click as a convenience.

### IN-03: Layout test asserts class strings, not layout

**File:** `frontend/__tests__/layout.test.tsx:27`
**Issue:** jsdom loads no Tailwind CSS, so `toHaveClass("lg:grid-cols-...")` only checks that the string is in the source. It passes while the real grid is broken and fails on a harmless reorder of utility classes.
**Fix:** Keep the DOM-order assertion (lines 30-38), which is meaningful. Cover the grid in the Playwright E2E tests, or accept this as a source-text check and rename it.

### IN-04: `CHART_Y_WIDTH` is exported but unused outside its file

**File:** `frontend/components/MainChart.tsx:8`
**Issue:** A grep across `frontend/` finds no importer. The export suggests a shared axis width with `PnlChart` that does not exist.
**Fix:** Drop `export`, or use the constant in `PnlChart` as intended.

### IN-05: The default ticker "AAPL" is hardcoded in two places

**File:** `frontend/app/page.tsx:24` and `frontend/app/page.tsx:87`
**Issue:** The initial selection and the post-reset selection are hardcoded, and the layout test also depends on the value. If AAPL is removed from the watchlist and the page reloads, the main chart shows AAPL anyway.
**Fix:** Define `DEFAULT_SELECTION`, or select the first loaded watchlist ticker after the first `refresh`.

### IN-06: Missing assets return the index page with status 200

**File:** `backend/app/frontend.py:35-36`
**Issue:** `/_next/missing.js` and `/favicon.ico` return `index.html` with 200 and `text/html` (verified). A stale hashed bundle URL then yields HTML where JavaScript was requested, which gives a confusing parse error in the browser. This matches the plan ("unknown non-`/api` paths fall back to `index.html`") but is broader than an SPA needs.
**Fix:** Optional. Return the index only when the last path segment has no file extension, and let other misses fall through to the JSON 404.

---

_Reviewed: 2026-11-22_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
