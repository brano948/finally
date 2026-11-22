---
phase: 05-trading-terminal-frontend
verified: 2026-11-22T23:00:00Z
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
  - .planning/phases/05-trading-terminal-frontend/05-09-PLAN.md
  - .planning/phases/05-trading-terminal-frontend/05-09-SUMMARY.md
  - .planning/phases/05-trading-terminal-frontend/05-10-PLAN.md
  - .planning/phases/05-trading-terminal-frontend/05-10-SUMMARY.md
  - backend/app/config.py
  - backend/app/frontend.py
  - backend/app/main.py
  - backend/tests/api/test_frontend.py
  - frontend/__tests__/dashboard-errors.test.tsx
  - frontend/app/page.tsx
  - frontend/components/Header.tsx
  - frontend/components/LoadBanner.tsx
covered_digest: "v4:sha256:bdf9a97cdef6a4028a06b52f4ff4f109dd20ccec7bacde6a442eb3fa16492dac"
behavior_unverified: 3
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 4/5
  gaps_closed:
    - "NUL path: GET /%00 returned 500 (WR-01 original, plan 05-09)"
    - "Watchlist rejection left no banner (WR-02 original, plan 05-10)"
    - "Failed reset showed the portfolio-load banner with a Retry that did not retry the reset (WR-03 original, plan 05-10)"
  gaps_remaining:
    - "Same fallback defect class on the production runtime: an over-long path segment still returns 500"
  regressions: []
gaps:
  - truth: "SC1 / UI-01: any unknown non-/api path returns index.html (no request path crashes the static fallback)"
    status: partial
    reason: "The NUL case is fixed, but page_for still calls Path.resolve() unguarded. Reproduced in the project's runtime image (localhost/finally, Python 3.12.16, Linux) with the current backend/app mounted: GET /<300 chars> raises OSError(36, 'File name too long') inside the 404 handler (an ASGI exception, a 500 for a real client). / , /x/y, and a NUL path return 200; /api/zz returns 404. On Windows (the dev host) the same input does not raise, so local pytest cannot catch it. This is review finding WR-01 (05-REVIEW.md), still open in 05-REVIEW-DISPOSITION.md."
    artifacts:
      - path: "backend/app/frontend.py"
        issue: "page_for guards only NUL; resolve()/is_file() can raise OSError (ENAMETOOLONG) or ValueError on untrusted input"
    missing:
      - "Wrap resolve/is_relative_to/is_file in try/except (OSError, ValueError) returning the index, replacing the NUL special case"
      - "Add '/' + 'a'*300 to the regression parametrisation (only meaningful in the Linux container or CI)"
behavior_unverified_items:
  - truth: "Price cell flash fades over about 500 ms (flash-up/flash-down set transition:none for the 100 ms hold, then flash-fade runs a 500 ms background-color transition)"
    test: "Load the page, watch AAPL's price cell on an uptick and a downtick; repeat with prefers-reduced-motion"
    expected: "Green or red tint appears at once and fades over about 500 ms; with reduced motion the tint shows for 500 ms with no animation"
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
    why_human: "No browser has rendered the page; only the HTTP layer and mocked React tests were exercised"
  - test: "Live NUL and API paths: curl --path-as-is -s -o /dev/null -w '%{http_code}' http://localhost:8000/%00, and the same under /api/"
    expected: "200 for /%00, 404 for /api/%00 (deferred check from plan 05-09)"
    why_human: "Plan 05-09 deferred the live curl; unit tests cover it through TestClient"
  - test: "Stop the backend after page load, click Reset; restart the backend and click Retry (deferred check from plan 05-10)"
    expected: "Banner 'Could not reset your portfolio.' appears; after restart Retry repeats the reset and clears the banner. Also force a /api/watchlist failure: the load banner appears"
    why_human: "Unit tests cover the flow with mocked requests; needs a failing real backend"
  - test: "Layout at 375, 768 and 1440 px"
    expected: "1440: two columns, no page scroll, panels scroll internally. 768/375: one stacked column, no horizontal scroll, Watchlist panel not collapsed (it has no minimum height and UI-SPEC wants 320/280/240/240/160 px minimums that are not all set)"
    why_human: "jsdom has no layout engine; 05-UI-REVIEW.md (16/24) records spec deviations here"
  - test: "Click a watchlist row and a positions row; check main chart and P&L chart"
    expected: "Main chart switches to that ticker; the two charts' Y-axis columns line up; sticky positions header stays put"
    why_human: "Visual alignment and sticky behaviour"
  - test: "Tab through the page"
    expected: "Visible primary-colour focus ring on Reset, watchlist rows and remove buttons, Add, trade inputs, Buy, Sell, Retry"
    why_human: "Focus-visible rendering"
  - test: "Buy 2 AAPL via the UI, wait 30 s, then Sell, then Reset portfolio"
    expected: "Cash falls, position row and heatmap cell appear, P&L chart shows startup, post-trade and 30 s points; Sell reverses; Reset returns $10,000, no positions, ten default tickers, AAPL selected"
    why_human: "End to end in a browser; React handlers and refresh wiring ran only under mocks"
  - test: "Dev server (npm run dev) with the /api rewrite and compress:false"
    expected: "SSE events arrive unbuffered through the rewrite"
    why_human: "No dev server was run in plan 08"
---

# Phase 5: Trading Terminal Frontend Verification Report

**Phase Goal:** A user opens `http://localhost:8000` and sees a dark, data-dense terminal with live prices that they can trade from, without any chat yet
**Verified:** 2026-11-22
**Status:** gaps_found
**Re-verification:** Yes, after gap closure (plans 05-09 and 05-10)

## Re-verification of the Prior Gaps

| Prior gap | Plan | Verdict | Evidence |
|-----------|------|---------|----------|
| `GET /%00` returns 500 | 05-09 | CLOSED | `frontend.py:31-32` returns the index when the path contains `"\x00"`. `test_frontend.py` has `test_nul_byte_path_serves_index` (`/%00`, `/foo%00.js`) and `test_nul_byte_api_path_keeps_json_404`. `pytest tests/api/test_frontend.py` run this session: 14 passed. In the runtime image (Python 3.12.16 Linux) with the current `backend/app` mounted, a NUL path returned 200. |
| Watchlist rejection leaves no banner (WR-02 old) | 05-10 | CLOSED | `page.tsx:39` `setLoadError(p.status === "rejected" \|\| w.status === "rejected")`; test "a rejected watchlist request shows the load banner and Retry reloads it". |
| Failed reset shows load banner, Retry does not retry reset (WR-03 old) | 05-10 | CLOSED | `page.tsx:30,87,94,110-114`: separate `resetFailed` state, `<LoadBanner message={RESET_ERROR} onRetry={reset} />`; `LoadBanner.tsx` takes an optional `message`. Tests "failed reset shows the reset message" and "Retry ... repeats the reset" pass. |

Not closed: the same defect class (unguarded `Path.resolve()`) still crashes on a different input, see Gaps.

## Goal Achievement

The goal is achieved on the happy path: the backend serves the static export, the SPA reads the SSE stream and REST endpoints, and every panel the roadmap lists exists, is imported by `page.tsx` and receives live data. One reproduced defect on the production runtime contradicts the literal wording of SC1/UI-01 ("any unknown non-`/api` path returns `index.html`"), so the verdict stays `gaps_found`. Browser-only checks are listed in `human_verification`.

### Observable Truths (roadmap Success Criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | FastAPI serves the static export at `/`; unknown non-`/api` path returns the same page; dark header with live total, cash, connection dot | PARTIAL (gap) | Container probe: `/`, `/x/y`, NUL path return 200; `/api/zz` 404 JSON. `Header.tsx` renders Total, Cash and the status dot. Over-long path segment: 500 on Linux (see Gaps). Dot recovery in a real EventSource is human. |
| 2 | Ten tickers with price and daily change %; flash fading about 500 ms; sparklines capped at 120; "market closed" only when `market_closed` | VERIFIED for logic; fade timing is human | Unchanged since the prior verification: `usePrices.ts` `MAX_POINTS = 120`, `useFlash`/`flashClass`, CSS `.flash-fade`, `marketClosed === true` label. Re-run: 81 vitest tests pass. |
| 3 | Clicking a ticker shows a larger price-over-time chart | VERIFIED (click-through is human) | `Watchlist` `onSelect` -> `page.tsx` `MainChart ticker={selected} data={history[selected]}` (page.tsx:127). |
| 4 | Buy with no confirmation: cash falls, position row, heatmap by weight and P&L %, P&L chart; Sell reverses | VERIFIED at code and REST level; UI run is human | `trade()` -> `api.trade` -> `refresh()` (page.tsx:55-63); `PositionsTable`, `Heatmap` (Recharts Treemap), `PnlChart` wired at page.tsx:129-133. |
| 5 | Reset returns to $10,000, no positions, default watchlist; frontend tests for flash and portfolio calculations pass | VERIFIED | `reset()` -> `api.reset()` -> `refresh()`, select AAPL, remount `TradeBar` (page.tsx:84-98); failure path now has its own banner and retry. Vitest: 15 files, 81 tests pass; `tsc --noEmit` exit 0; `eslint .` exit 0 (all re-run this session). |

**Score:** 4/5 roadmap criteria verified, SC1 partial. 3 truths are present and wired but behavior-unverified (flash fade, dot recovery, treemap geometry).

### Required Artifacts

| Artifact | Status | Details |
|----------|--------|---------|
| `backend/app/frontend.py` | VERIFIED, one defect | substantive, wired from `main.py` `mount_frontend`; over-long-segment 500 remains |
| `backend/tests/api/test_frontend.py` | VERIFIED | 14 tests pass; no over-long-path case |
| `frontend/app/page.tsx` | VERIFIED | all components imported and used; reset/load error states wired |
| `frontend/components/LoadBanner.tsx` | VERIFIED | `message` prop with default; used twice in `page.tsx` |
| `frontend/__tests__/dashboard-errors.test.tsx` | VERIFIED | 6 tests, in the 81 passing |
| Remaining phase artifacts (Header, Watchlist, Sparkline, Heatmap, PnlChart, MainChart, PositionsTable, TradeBar, Panel, lib/*, next.config.ts, globals.css) | VERIFIED | unchanged and verified in the prior pass; suite still green |

### Key Link Verification

| From | To | Status |
|------|----|--------|
| `page.tsx` -> `api.reset` / `reset()` -> `LoadBanner onRetry={reset}` | WIRED (page.tsx:89, 111) |
| `page.tsx` `refresh` -> `LoadBanner onRetry={refresh}` | WIRED (page.tsx:113) |
| `main.py` -> `mount_frontend(app, static_dir())` | WIRED |
| `frontend.py` handler -> `http_error_handler` for API 404 | WIRED (frontend.py:42) |
| Other page -> component and lib links | WIRED (unchanged; the `verify.key-links` tool does not resolve the `@/` alias, a known false negative) |

### Data-Flow Trace (Level 4)

Unchanged and FLOWING: Watchlist/sparklines from SSE, Header/Positions/Heatmap from `/api/portfolio` plus live prices, P&L from `/api/portfolio/history` (30 s poll), main chart from SSE accumulation.

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Backend frontend tests | `uv run --extra dev pytest tests/api/test_frontend.py` | 14 passed | PASS |
| Frontend tests | `npx vitest run` | 15 files, 81 passed | PASS |
| Typecheck, lint | `npx tsc --noEmit`, `npx eslint .` | both exit 0 | PASS |
| Fallback in runtime image (Python 3.12 Linux, current `backend/app`, `frontend/out`) | ASGI calls for `/`, `/x/y`, NUL, `/api/zz` | 200, 200, 200, 404 | PASS |
| Same harness, `/` + 300 x `a` | ASGI call | `OSError(36, 'File name too long')` raised | FAIL |
| Full backend suite | not re-run (summary reports 439 passed; not needed for this verdict) | n/a | SKIPPED |

### Probe Execution

Step 7c: SKIPPED. No probe scripts declared or present.

### Requirements Coverage

All 13 IDs are in plan frontmatter and REQUIREMENTS.md (marked Complete, Phase 5). No orphans; UI-13 and UI-14 map to Phase 6.

| Requirement | Source Plan | Status | Evidence |
|-------------|-------------|--------|----------|
| UI-01 | 05-02, 05-09 | PARTIAL | NUL fixed; over-long segment path 500s on Linux |
| UI-02 | 05-03, 05-05, 05-10 | SATISFIED (dot recovery human) | Header, status tests, load banner on watchlist failure |
| UI-03 | 05-03, 05-04 | SATISFIED | 120 cap, sparkline per row |
| UI-04 | 05-03, 05-04 | SATISFIED in logic; fade timing human | `flash.ts`, CSS |
| UI-05 | 05-07 | SATISFIED | MainChart and selection |
| UI-06 | 05-03, 05-06 | SATISFIED in data; geometry human | Heatmap Treemap |
| UI-07 | 05-06 | SATISFIED | PnlChart with $10,000 baseline |
| UI-08 | 05-07 | SATISFIED | PositionsTable |
| UI-09 | 05-03, 05-05 | SATISFIED | TradeBar, no dialog |
| UI-10 | 05-03, 05-05, 05-10 | SATISFIED | `reset()` plus reset-specific failure banner and retry |
| UI-11 | 05-05 | SATISFIED | `marketClosed === true` only |
| UI-12 | 05-01, 05-08 | SATISFIED in source; layout human | theme tokens, Tailwind, `lg:` grid; 05-UI-REVIEW.md lists spec deviations (panel minimum heights, chrome) as non-blocking |
| TEST-03 | 05-01, 05-03 | SATISFIED | flash, portfolio, heatmap tests pass |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `backend/app/frontend.py` | 31-33 | resolve() guarded for NUL only | Blocker for UI-01 wording (gap) | OSError on over-long segment, Linux |
| `frontend/app/page.tsx` | 87, 110-114 | `resetFailed` cleared only by `reset()` (review WR-02): stale banner after a later successful trade/refresh, Retry re-runs a destructive reset; it also hides a concurrent load error | Warning | wrong banner state; not a goal blocker |
| `frontend/app/page.tsx` | 21-138 | 110-line component (review WR-04) | Info | maintainability |
| `frontend/components/LoadBanner.tsx` | 9-10 | no `role="alert"` (IN-01) | Info | not announced to screen readers |
| `backend/app/frontend.py` | 40-41 | missing assets answer 200 HTML (IN-02) | Info | follows the spec wording |

No TBD/FIXME/XXX markers in files changed by plans 05-09 and 05-10. Review: 0 critical, 3 warning, 2 info; all dispositions still `open`. Security (05-SECURITY.md) and validation (05-VALIDATION.md) are advisory and were not re-derived.

### Human Verification Required

See `human_verification` in the frontmatter (8 items) and the three `behavior_unverified_items`. They include the two deferred end-of-phase browser checks from plans 05-09 (live `/%00` curl) and 05-10 (Reset with backend stopped).

### Gaps Summary

One gap remains. The NUL fix from plan 05-09 is real and tested, but the review finding WR-01 shows (and I reproduced in the Python 3.12 Linux runtime image) that `page_for` still raises on over-long path segments, so "any unknown non-/api path returns index.html" does not hold in production. The fix is a few lines: wrap the resolve/is_file block in `try/except (OSError, ValueError)` returning the index, and add a long-segment test case. Both plan 05-10 gaps are closed. The stale reset banner (review WR-02) is a warning, not a goal blocker. After the over-long path fix the phase status becomes `human_needed` on the browser-only items.

---

_Verified: 2026-11-22_
_Verifier: Claude (gsd-verifier)_
