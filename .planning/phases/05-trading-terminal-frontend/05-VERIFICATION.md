---
phase: 05-trading-terminal-frontend
verified: 2026-11-22T18:00:00Z
status: gaps_found
score: 4/5 roadmap success criteria verified (SC1 partial; every SC also carries browser-only human items)
covered_files:
  - .planning/phases/05-trading-terminal-frontend/05-01-PLAN.md
  - .planning/phases/05-trading-terminal-frontend/05-01-SUMMARY.md
  - .planning/phases/05-trading-terminal-frontend/05-02-PLAN.md
  - .planning/phases/05-trading-terminal-frontend/05-02-SUMMARY.md
  - .planning/phases/05-trading-terminal-frontend/05-03-PLAN.md
  - .planning/phases/05-trading-terminal-frontend/05-03-SUMMARY.md
  - .planning/phases/05-trading-terminal-frontend/05-04-PLAN.md
  - .planning/phases/05-trading-terminal-frontend/05-04-SUMMARY.md
  - .planning/phases/05-trading-terminal-frontend/05-05-PLAN.md
  - .planning/phases/05-trading-terminal-frontend/05-05-SUMMARY.md
  - .planning/phases/05-trading-terminal-frontend/05-06-PLAN.md
  - .planning/phases/05-trading-terminal-frontend/05-06-SUMMARY.md
  - .planning/phases/05-trading-terminal-frontend/05-07-PLAN.md
  - .planning/phases/05-trading-terminal-frontend/05-07-SUMMARY.md
  - .planning/phases/05-trading-terminal-frontend/05-08-PLAN.md
  - .planning/phases/05-trading-terminal-frontend/05-08-SUMMARY.md
  - backend/app/config.py
  - backend/app/frontend.py
  - backend/app/main.py
  - frontend/app/globals.css
  - frontend/app/page.tsx
  - frontend/components/Header.tsx
  - frontend/components/Heatmap.tsx
  - frontend/components/MainChart.tsx
  - frontend/components/Panel.tsx
  - frontend/components/PnlChart.tsx
  - frontend/components/PositionsTable.tsx
  - frontend/components/TradeBar.tsx
  - frontend/components/Watchlist.tsx
  - frontend/lib/flash.ts
  - frontend/lib/heatmap.ts
  - frontend/lib/portfolio.ts
  - frontend/lib/usePrices.ts
  - frontend/next.config.ts
covered_digest: "v4:sha256:31177d3e9606cb30811e62bccf35a625453e399d57a030b0e32b73a7b6c0706f"
behavior_unverified: 3
overrides_applied: 0
gaps:
  - truth: "SC1 / plan 05-02: an unknown non-/api path returns the index page (and no request path crashes the static fallback)"
    status: partial
    reason: "Reproduced: GET /%00 against the real app with STATIC_DIR=frontend/out returns 500 {error: internal_error}. page_for() calls Path.resolve() on a path with an embedded NUL, which raises ValueError inside the 404 handler (review WR-01, disposition still open). Ordinary unknown paths (/, /some/deep/path, /positions/x) return 200 text/html and /api/nope keeps the JSON 404."
    artifacts:
      - path: "backend/app/frontend.py"
        issue: "line 28 resolves the raw request path with no NUL guard"
    missing:
      - "Return the index (or 404) when the path contains a NUL byte; add a test asserting GET /%00 is not 500"
  - truth: "Plan 05-05: load failure is surfaced and Retry works; a failed Reset reports a reset-specific error"
    status: partial
    reason: "WR-02: refresh() only sets loadError from the portfolio request, so a rejected api.watchlist() leaves an empty watchlist with no banner (page.tsx:36). WR-03: a failed reset calls setLoadError(true), which shows 'Could not load your portfolio.' and Retry calls refresh, not reset (page.tsx:89-91, 106). Neither affects the happy-path goal; both are user-visible error-handling defects, still open in 05-REVIEW-DISPOSITION.md."
    artifacts:
      - path: "frontend/app/page.tsx"
        issue: "loadError ignores watchlist rejection; reset failure reuses the portfolio-load banner"
    missing:
      - "setLoadError(p.status === 'rejected' || w.status === 'rejected')"
      - "A reset-specific error message whose retry calls reset"
behavior_unverified_items:
  - truth: "Price cell flash fades over about 500 ms (flash-up/flash-down set transition:none for the 100 ms hold, then flash-fade runs a 500 ms background-color transition)"
    test: "Load the page, watch AAPL's price cell on an uptick and a downtick; repeat with prefers-reduced-motion"
    expected: "Green or red tint (alpha 0.35) appears at once and fades over about 500 ms; with reduced motion the tint shows for 500 ms with no animation"
    why_human: "Unit tests assert class presence with fake timers; jsdom runs no CSS, so the transition and alpha are unobserved"
  - truth: "Connection dot goes yellow/red when the stream drops and returns to green on recovery"
    test: "With the page open, stop then restart the backend"
    expected: "Dot goes yellow (reconnecting), red after 5 s or on a closed source, then green after recovery"
    why_human: "The state machine is unit-tested with a fake EventSource; real EventSource behaviour against uvicorn is not exercised"
  - truth: "Heatmap rectangles are sized by weight and colored by P&L % in a real browser"
    test: "Buy AAPL and one more ticker; inspect the treemap"
    expected: "Rectangles fill the panel in proportion to market value, green above cost and red below, labels only on cells wider than 56 px and taller than 32 px"
    why_human: "Treemap geometry comes from Recharts at runtime; tests cover only the cell data and fill strings"
human_verification:
  - test: "Open http://localhost:8000 through the backend-served build (podman or uvicorn with STATIC_DIR=frontend/out)"
    expected: "Dark terminal loads, ten tickers stream, header shows cash $10,000 and a live Total, dot is green"
    why_human: "Only the HTTP layer was probed (index served, API and SSE respond); no browser rendered the page"
  - test: "Layout at 375, 768 and 1440 px"
    expected: "1440: two columns, no page scroll, panels scroll internally. 768/375: one stacked column, no horizontal scroll, Watchlist panel not collapsed (it has no minimum height and UI-SPEC wants 320/280/240/240/160 px minimums that are not all set)"
    why_human: "jsdom has no layout engine; plan 08 SUMMARY lists this as unobserved"
  - test: "Click a watchlist row and a positions row; check main chart and P&L chart"
    expected: "Main chart switches to that ticker; the two charts' Y-axis columns (64 px each) line up; sticky positions header stays put"
    why_human: "Visual alignment and sticky behaviour"
  - test: "Tab through the page"
    expected: "Visible primary-colour focus ring on Reset, watchlist rows and remove buttons, Add, trade inputs, Buy, Sell"
    why_human: "Focus-visible rendering"
  - test: "Buy 2 AAPL via the UI, wait 30 s, then Sell, then Reset portfolio"
    expected: "Cash falls, position row and heatmap cell appear, P&L chart shows startup, post-trade and 30 s points; Sell reverses; Reset returns $10,000, no positions, ten default tickers, AAPL selected"
    why_human: "End to end in a browser. The REST calls were probed with curl (buy returned a fill at 189.95, reset returned 10000) but the React handlers and refresh wiring ran only under mocks"
  - test: "Dev server (npm run dev) with the /api rewrite and compress:false"
    expected: "SSE events arrive unbuffered through the rewrite"
    why_human: "Plan 08 SUMMARY states no dev server was run"
  - test: "Force a /api/portfolio failure"
    expected: "Banner 'Could not load your portfolio.' with Retry; see gap WR-02/WR-03 for the known mismatches"
    why_human: "Needs a failing backend"
---

# Phase 5: Trading Terminal Frontend Verification Report

**Phase Goal:** A user opens `http://localhost:8000` and sees a dark, data-dense terminal with live prices that they can trade from, without any chat yet
**Verified:** 2026-11-22
**Status:** gaps_found
**Re-verification:** No, initial verification

## Goal Achievement

The code delivers the goal on the happy path. The backend serves the static export, the SPA reads the SSE stream and REST endpoints, and every panel the roadmap lists exists, is imported by `page.tsx` and receives live data. One reproduced backend defect (NUL path gives 500) contradicts the literal wording of SC1, so the verdict is `gaps_found`. Browser-only checks remain and are listed below; they would make the status `human_needed` once the gap is closed.

### Observable Truths (roadmap Success Criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | FastAPI serves the static export at `/`; unknown non-`/api` path returns the same page; dark header with live total, cash, connection dot green/yellow/red and recovery | PARTIAL (gap) | Live `TestClient` against `frontend/out` and a real uvicorn on :8011: `/`, `/some/deep/path`, `/positions/x` return 200 `text/html` with the same 11385-byte index; `/api/nope` returns JSON 404; `/api/health` 200. `Header.tsx` renders Total (`liveTotal` of cash, positions and SSE prices), Cash and a `h-3 w-3` dot (`bg-up`, `bg-accent`, `bg-down`). `nextStatus` and the reopen/5 s timers are exercised in `status.test.ts` with a fake EventSource. Defect: `GET /%00` returns 500 (see gaps). Dot recovery in a real EventSource is a human item. |
| 2 | Ten tickers with price and daily change %; flash green/red fading in about 500 ms; sparklines fill progressively, max 120; "market closed" only when `market_closed` is true | VERIFIED for logic, fade timing is human | `usePrices.ts` appends per tick via `appendPoint`, capped by `MAX_POINTS = 120`; `Watchlist.tsx` `useFlash` uses `flashClass` on raw numbers (hold 100 ms, 500 ms reduced motion); `globals.css` has `.flash-fade { transition: background-color 500ms }` and flash classes with `transition: none`; `Header.tsx:35` renders the label only when `marketClosed === true`, fed by `data.market_closed`. SSE probe returned the batched payload. 75 vitest tests pass including watchlist, flash, prices, status, header. The CSS fade itself is `PRESENT_BEHAVIOR_UNVERIFIED` (human item 1). |
| 3 | Clicking a ticker shows a larger price-over-time chart in the main chart area | VERIFIED (click-through is human) | `Watchlist` row `onClick`/Enter/Space calls `setSelected`; `page.tsx` passes `history[selected]` to `MainChart`, a Recharts `LineChart` fed by `toSeriesPoints`; `selection.test.ts`, `chart.test.ts` pass. Series is `{i, v}` (untimestamped, X axis hidden): acceptable reading of "price over time". |
| 4 | Buy with no confirmation: cash falls, position row, heatmap rectangle by weight and P&L %, P&L chart with snapshots; Sell reverses | VERIFIED at code and REST level, UI run is human | `TradeBar` calls `onTrade` -> `api.trade` -> `POST /api/portfolio/trade`, no `confirm`/dialog; `page.tsx` `refresh()` re-fetches watchlist, portfolio and history after each trade. Live probe: buy of 2 AAPL filled at 189.95 and `/api/portfolio` returned the shape the UI consumes. `PositionsTable` shows ticker, qty, avg cost, price, P&L, % (via `positionView`, `pct = (price/avg - 1) * 100`); `Heatmap` is a Recharts `Treemap` sized by `market_value` with `pnlFill`; `PnlChart` plots `/api/portfolio/history` with a $10,000 `ReferenceLine`, re-polled every 30 s. Heatmap geometry and the UI-driven flow are human items. |
| 5 | Reset returns the screen to $10,000, no positions, default watchlist; frontend tests for flash trigger and portfolio calculations pass | VERIFIED (failure path has a gap) | `Header` Reset -> `api.reset()` -> `POST /api/portfolio/reset`, then `refresh()`, select AAPL, remount `TradeBar`. Live probe: reset returned `cash_balance: 10000.0`. Vitest: 14 files, 75 tests pass (re-run this session) including `flash.test.tsx`, `watchlist.test.tsx`, `portfolio.test.ts`, `heatmap.test.ts`. Reset failure shows the wrong banner (WR-03, see gaps). |

**Score:** 4/5 roadmap criteria verified, SC1 partial. 3 truths are present and wired but behavior-unverified (flash fade, dot recovery, treemap geometry).

### Required Artifacts

`verify.artifacts` on all eight plans: 40 of 41 pass. The single miss is `frontend/components/Header.tsx` in plan 05-05 (`Missing pattern: market_closed`). This is a naming mismatch, not a stub: Header takes the camelCase prop `marketClosed`, and `usePrices.ts` maps `data.market_closed` to it. Info only.

| Artifact | Status | Details |
|----------|--------|---------|
| `backend/app/frontend.py`, `config.py`, `main.py` (`mount_frontend`, `static_dir`) | VERIFIED, one defect | 11 tests in `test_frontend.py` pass; NUL-path defect noted |
| `frontend/app/page.tsx` | VERIFIED | Imports and renders all eight components, wired to `usePrices` and `api` |
| `frontend/components/{Header,Watchlist,Sparkline,Heatmap,PnlChart,MainChart,PositionsTable,TradeBar,Panel,LoadBanner}.tsx` | VERIFIED | Substantive, no stubs, no TBD/FIXME/XXX/TODO/HACK markers in any file modified by the phase |
| `frontend/lib/*` | VERIFIED | Pure helpers with tests |
| `frontend/next.config.ts` | VERIFIED | `output: "export"` in production, `/api` rewrite and `compress: false` |
| `frontend/out/` (gitignored build) | VERIFIED | `index.html` contains the app shell; built HTML contains the Panel `px-4 ... font-semibold` classes. `Panel.tsx` mtime is about 100 s newer than `index.html`, but the built classes match source, and `out/` is rebuilt by the Containerfile. |

### Key Link Verification

`verify.key-links` reports 0 to 1 of 2 to 4 links wired on every plan. These are false negatives: the tool does not resolve the `@/` alias or relative imports (for example `page.tsx` -> `@/lib/portfolio`). Manual grep confirms every listed import exists and the imported symbol is used.

| From | To | Status |
|------|----|--------|
| `page.tsx` -> `usePrices`, `api`, `liveTotal`, `positionView`, `nextSelection`, eight components | WIRED | imports at lines 4-17, used in render and handlers |
| `Heatmap` -> `toHeatCells` -> `weights`/`pnlFill` | WIRED | `heatmap.ts:1` |
| `PnlChart` -> `toPnlPoints` | WIRED | `PnlChart.tsx:4` |
| `PositionsTable` -> `toPositionRows` -> `formatQty`/`money`/`pct` | WIRED | `positions.ts:1` |
| `MainChart` -> `toSeriesPoints` | WIRED | `MainChart.tsx:4` |
| `TradeBar` -> `tradeMessage`, `Watchlist` -> `flashClass` | WIRED | |
| `main.py` -> `mount_frontend(app, static_dir())` | WIRED | `main.py:57` |
| `frontend.py` -> `http_error_handler` | WIRED | `frontend.py:37` |
| `next.config.ts` -> backend `/api` | WIRED (dev only) | rewrite present; unobserved at runtime |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Real Data | Status |
|----------|---------------|--------|-----------|--------|
| Watchlist, sparklines | `prices`, `history` | `EventSource /api/stream/prices` (live SSE payload seen) | Yes | FLOWING |
| Header | `total`, `cash` | `/api/portfolio` + live prices | Yes | FLOWING |
| Positions, Heatmap | `portfolio.positions` + `prices` | `/api/portfolio` | Yes | FLOWING |
| P&L chart | `snapshots` | `/api/portfolio/history`, polled 30 s | Yes | FLOWING |
| Main chart | `history[selected]` | SSE accumulation | Yes | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Frontend unit tests | `npx vitest run` in `frontend/` | 14 files, 75 passed | PASS |
| Typecheck | `npx tsc --noEmit` | exit 0 | PASS |
| Lint | `npx eslint .` | exit 0 | PASS |
| Backend frontend tests | `pytest tests/api/test_frontend.py` | 11 passed | PASS |
| Index and fallback | TestClient and uvicorn :8011 with `STATIC_DIR=frontend/out` | `/`, deep path 200 text/html; `/api/nope` 404 JSON | PASS |
| NUL path | `GET /%00` | 500 `internal_error` | FAIL |
| Trade, reset, SSE over HTTP | curl against :8011 | buy filled, reset returned 10000, SSE emitted batched prices | PASS |
| Full backend suite (436 passed per summaries) | not re-run (one flaky test is excluded; full run not needed for this verdict) | n/a | SKIPPED |

### Probe Execution

Step 7c: SKIPPED. No probe scripts declared in any plan and none under `scripts/*/tests/`.

### Requirements Coverage

All 13 IDs appear in plan frontmatter and in REQUIREMENTS.md (all marked Complete, Phase 5). No orphaned IDs: UI-13 and UI-14 map to Phase 6.

| Requirement | Source Plan | Status | Evidence |
|-------------|-------------|--------|----------|
| UI-01 | 05-02 | PARTIAL | Serving and fallback verified; `/%00` returns 500 |
| UI-02 | 05-03, 05-05 | SATISFIED (dot recovery human) | `Header`, `nextStatus` tests |
| UI-03 | 05-03, 05-04 | SATISFIED | 120 cap, sparkline per row |
| UI-04 | 05-03, 05-04 | SATISFIED in logic; fade timing human | `flash.ts`, CSS |
| UI-05 | 05-07 | SATISFIED | MainChart and selection |
| UI-06 | 05-03, 05-06 | SATISFIED in data; geometry human | Heatmap Treemap |
| UI-07 | 05-06 | SATISFIED | PnlChart with $10,000 baseline |
| UI-08 | 05-07 | SATISFIED | PositionsTable |
| UI-09 | 05-03, 05-05 | SATISFIED | TradeBar, no dialog |
| UI-10 | 05-03, 05-05 | SATISFIED on success; failure messaging gap (WR-03) | `reset()` |
| UI-11 | 05-05 | SATISFIED | `marketClosed === true` only |
| UI-12 | 05-01, 05-08 | SATISFIED in source; layout human | tokens in `globals.css` (`#0d1117`, `#ecad0a`, `#209dd7`, `#753991`), Tailwind, `lg:` grid |
| TEST-03 | 05-01, 05-03 | SATISFIED | flash, portfolio, heatmap tests pass |

### Plan versus UI-SPEC Deviations (rulings)

| Deviation | Ruling |
|-----------|--------|
| Positions empty copy "No positions yet" vs spec "No open positions" | Accepted. Plans 05-06 and 05-07 explicitly specify "No positions yet"; no roadmap criterion depends on the copy. Info. |
| Positions rows in input order, not market-value descending | Accepted as minor. Spec-only; no success criterion or requirement mentions ordering. Info. |
| Chart series untimestamped `{i, v}` | Accepted. SC3 asks for "price over time"; tick order is time order and the series is capped at 120. Info. |
| Trade bar at the bottom of the right column rather than between charts and Positions | Accepted. Plan 08 specifies positions then trade bar, and the code follows the plan. Info. |
| UI-SPEC minimum panel heights below lg not set (Watchlist has none; charts 128 to 160 px vs 240 to 280 px) | Warning, folded into the 375/768 human layout check. No requirement states heights, but a collapsed Watchlist at 375 px would hurt usability. |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `backend/app/frontend.py` | 28 | unguarded `Path.resolve()` on raw path | Blocker for SC1 wording (gap) | `/%00` returns 500 |
| `frontend/app/page.tsx` | 36, 89-91 | error state conflation (WR-02, WR-03) | Warning (gap) | wrong or missing banner |
| `frontend/app/page.tsx` | 19-130 | 110-line component (WR-04) | Info | maintainability |
| `frontend/app/page.tsx` | 45 | empty `.catch(() => {})` (IN-01) | Info | silent stale P&L chart |
| `frontend/components/PositionsTable.tsx` | 47-52 | mouse-only row select (IN-02) | Info | keyboard users cannot select from positions |
| Others | n/a | IN-03 to IN-06 | Info | see `05-REVIEW.md` |

All 10 review findings are still `open` in `05-REVIEW-DISPOSITION.md`; none was triaged. No TBD/FIXME/XXX debt markers exist in phase files.

### Human Verification Required

See the `human_verification` list in the frontmatter (7 items): serve the build and open `http://localhost:8000`; layout at 375/768/1440 px; row click, Y-axis alignment and sticky header; Tab focus ring; full Buy, Sell and Reset in the browser; dev-server SSE through the rewrite with `compress: false`; forced load failure. Three truths are recorded under `behavior_unverified_items`.

### Gaps Summary

1. **WR-01 (reproduced, trivial fix):** `GET /%00` returns 500 instead of the index. Add a NUL guard in `page_for` and a test.
2. **WR-02 and WR-03 (partial):** a watchlist load failure is silent, and a failed reset shows the portfolio-load banner with a Retry that does not retry the reset.

These are narrow, with one-line to few-line fixes. No stubs or orphaned components were found, and all other success criteria are backed by code, passing tests and live HTTP probes. After the gaps are closed the phase status becomes `human_needed` on the browser-only items. Side effect to note: a uvicorn instance started on port 8011 for the HTTP probe could not be stopped by this run (the process kill was denied); it uses a temp database and can be stopped manually.

---

_Verified: 2026-11-22_
_Verifier: Claude (gsd-verifier)_
