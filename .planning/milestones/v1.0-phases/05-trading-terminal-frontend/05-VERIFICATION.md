---
phase: 05-trading-terminal-frontend
verified: 2026-11-23T10:30:00Z
status: human_needed
score: 5/5 roadmap success criteria verified at code and test level; 3 behavior-unverified sub-truths routed to human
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
  - backend/app/frontend.py
  - backend/tests/api/test_frontend.py
  - frontend/__tests__/dashboard-errors.test.tsx
  - frontend/app/page.tsx
  - frontend/components/LoadBanner.tsx
covered_digest: "v4:sha256:c37c23b4b945d329d310c45a90e20443916383f94a3b536266628947734f85dd"
behavior_unverified: 3
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 4/5 roadmap success criteria (SC1 partial)
  gaps_closed:
    - "Over-long path segment returned 500 (WR-01): page_for now catches OSError and serves the index; reproduced 200 in the Linux runtime image (localhost/finally) with the current backend/app"
  gaps_remaining: []
  regressions: []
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
  - test: "Live NUL and API paths: curl --path-as-is -s -o /dev/null -w '%{http_code}' http://localhost:8000/%00, the same under /api/%00, and an over-long path such as /<300 x a>"
    expected: "200 for /%00 and the over-long path, 404 for /api/%00 (deferred check from plan 05-09). The ASGI-level probe in the runtime image already passed; this confirms it on the live server"
    why_human: "Needs the running server; unit tests use TestClient and the Linux probe called the ASGI app directly"
  - test: "Stop the backend after page load, click Reset; restart the backend and click Retry (deferred check from plan 05-10)"
    expected: "Banner 'Could not reset your portfolio.' appears; after restart Retry repeats the reset and clears the banner. Also force a /api/watchlist failure: the load banner appears"
    why_human: "Unit tests cover the flow with mocked requests; needs a failing real backend"
  - test: "Layout at 375, 768 and 1440 px"
    expected: "1440: two columns, no page scroll, panels scroll internally. 768/375: one stacked column, no horizontal scroll, Watchlist panel not collapsed"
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
audit_acknowledged:
  milestone: v1.0
  at: 2026-12-08
  status: human_needed
---

# Phase 5: Trading Terminal Frontend Verification Report

**Phase Goal:** A user opens `http://localhost:8000` and sees a dark, data-dense terminal with live prices that they can trade from, without any chat yet
**Verified:** 2026-11-23
**Status:** human_needed
**Re-verification:** Yes, after gap closure (plans 05-09, 05-10 and code-review fixes fbf4f53, d51f5ca)

## Re-verification of the Prior Gaps

| Prior gap | Fix | Verdict | Evidence |
|-----------|-----|---------|----------|
| Over-long path segment returns 500 (WR-01, the open gap in the previous report) | fbf4f53 | CLOSED | `backend/app/frontend.py:34-40` wraps `resolve()`, `is_relative_to()` and `is_file()` in `try/except OSError` and returns the index. `test_frontend.py:122-127` parametrises over-long paths and `:130-137` monkeypatches `Path.resolve` to raise OSError. Runtime probe below. |
| `GET /%00` returns 500 | plan 05-09 | CLOSED (still holds) | `frontend.py:32-33` returns the index for NUL paths. `test_nul_byte_path_serves_index` passes. |
| Watchlist rejection leaves no banner (WR-02 old) | plan 05-10 | CLOSED (still holds) | `page.tsx:41` sets `loadError` when watchlist or portfolio is rejected. |
| Failed reset shows load banner, Retry does not retry reset (WR-03 old) | plan 05-10 | CLOSED (still holds) | `page.tsx:31,92,100,116-117`: separate `resetFailed` state and a reset-specific banner whose Retry calls `reset`. |
| Reset-failure banner never cleared by later success (review WR-02) | d51f5ca | CLOSED for trade, add and remove | `page.tsx:60,71,81` clear `resetFailed` on success. Test "a successful action after a failed reset clears the reset message" passes. Residual: see Anti-Patterns. |
| Banner not announced to assistive tech (review IN-01) | d51f5ca | CLOSED | `LoadBanner.tsx:9` `role="alert"`; `:13` `type="button"`. Test "the banner is an alert and Retry is a plain button" passes. |

### Runtime probe of the WR-01 fix (Linux)

The unit test monkeypatches `Path.resolve`, and on Windows an over-long segment does not raise, so the unit test alone does not prove the Linux behaviour. The probe below ran the current `backend/app` mounted into the project's runtime image (`localhost/finally`, Python 3.12, Linux) and called the ASGI app directly (the image has no httpx for TestClient):

| Path | Status |
|------|--------|
| `/` | 200 |
| `/x/y` | 200 |
| `/%00` | 200 |
| `/` + 300 x `a` | 200 (previously raised `OSError(36, 'File name too long')`) |
| `/` + 25 segments of 200 x `a` | 200 |
| `/api/zz` | 404 |

The probe file was a temporary file removed after the run; no repository file was changed.

## Goal Achievement

The goal is achieved at code and test level. The backend serves the static export with an index fallback for every non-API GET or HEAD path, including the NUL and over-long cases. The SPA reads the SSE stream and REST endpoints, and every panel the roadmap lists exists, is imported by `page.tsx` and receives live data. Three sub-behaviours (flash fade timing, connection-dot recovery against a real EventSource, treemap geometry) and the browser checks cannot be exercised by an agent, so the status is `human_needed`.

### Observable Truths (roadmap Success Criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | FastAPI serves the static export at `/`; unknown non-`/api` path returns the same page; dark header with live total, cash, connection dot | VERIFIED (dot recovery routed to human, see behavior_unverified) | Runtime probe above; `Header.tsx` renders Total, Cash and status dot; `main.py` mounts `frontend.py` |
| 2 | Ten tickers with price and daily change %; flash fading about 500 ms; sparklines capped at 120; "market closed" only when `market_closed` | VERIFIED (fade timing routed to human, see behavior_unverified) | `usePrices.ts` `MAX_POINTS = 120`; flash classes in `flash.ts` and CSS `.flash-fade`; `marketClosed === true` label. Vitest passes. |
| 3 | Clicking a watchlist ticker shows a larger price-over-time chart | VERIFIED | `Watchlist` `onSelect` -> `setSelected` -> `MainChart ticker={selected} data={history[selected]}` (`page.tsx:129,134`) |
| 4 | Buy with no confirmation: cash falls, position row, heatmap by weight and P&L %, P&L chart; Sell reverses | VERIFIED at code and REST level (treemap geometry routed to human) | `trade()` -> `api.trade` -> `refresh()` (`page.tsx:57-66`); `PositionsTable`, `Heatmap`, `PnlChart` wired at `page.tsx:136-139` |
| 5 | Reset returns to $10,000, no positions, default watchlist; frontend tests for flash trigger and portfolio calculations pass | VERIFIED | `reset()` -> `api.reset()` -> `refresh()`, select AAPL, remount `TradeBar` (`page.tsx:89-104`); `npm test` 96/96 pass |

**Score:** 5/5 roadmap success criteria verified at code and test level. 3 behavior-unverified sub-truths (flash fade timing, dot recovery, treemap geometry) are excluded from the verified count and routed to human verification.

### Required Artifacts

| Artifact | Status | Details |
|----------|--------|---------|
| `backend/app/frontend.py` | VERIFIED | Substantive; NUL and OSError paths both guarded; wired from `main.py` |
| `backend/tests/api/test_frontend.py` | VERIFIED | Over-long parametrised cases and OSError simulation included; full backend suite 443 passed |
| `frontend/app/page.tsx` | VERIFIED | All panels imported and used; reset, load and action error states wired |
| `frontend/components/LoadBanner.tsx` | VERIFIED | `role="alert"`, `type="button"`, optional `message`; used twice in `page.tsx` |
| `frontend/__tests__/dashboard-errors.test.tsx` | VERIFIED | Includes the two new tests (clear-on-success, alert and button type); in the 96 passing |
| Other Phase 5 components (Header, Watchlist, Sparkline, Heatmap, PnlChart, MainChart, PositionsTable, TradeBar, lib/*) | VERIFIED | Unchanged since the prior pass; suite green |

### Key Link Verification

| From | To | Status |
|------|----|--------|
| `page.tsx` trade / addTicker / removeTicker success -> `setResetFailed(false)` | WIRED (`page.tsx:60,71,81`) |
| `page.tsx` `reset()` -> `LoadBanner onRetry={reset}` (reset message) | WIRED (`page.tsx:92-117`) |
| `page.tsx` `refresh` -> `LoadBanner onRetry={refresh}` (load message) | WIRED (`page.tsx:118`) |
| `main.py` -> `mount_frontend(app, static_dir())` | WIRED (prior pass; unchanged) |
| `frontend.py` handler -> `http_error_handler` for API 404 | WIRED (`frontend.py:46`) |

### Data-Flow Trace (Level 4)

Unchanged and FLOWING: Watchlist and sparklines from SSE; Header, Positions and Heatmap from `/api/portfolio` plus live prices; P&L from `/api/portfolio/history` (30 s poll); main chart from SSE accumulation.

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Full backend suite | `uv run --extra dev pytest -q` | 443 passed in 25.85s, 0 failed | PASS (count is 443, not the expected 440; all pass) |
| Frontend suite | `npm test` (vitest run) | 16 files, 96 passed | PASS |
| Lint | `npm run lint` | exit 0 | PASS |
| Typecheck | `npx tsc --noEmit` | exit 0 | PASS |
| Fallback in runtime image (Linux, current `backend/app`) | ASGI probe in `localhost/finally` | 200, 200, 200, 200, 200, 404 as tabled above | PASS |

### Probe Execution

Step 7c: SKIPPED. No `scripts/*/tests/probe-*.sh` files are declared or present for this phase.

### Requirements Coverage

All 13 IDs are listed in ROADMAP phase 5 and REQUIREMENTS.md (marked Complete, Phase 5). UI-13 and UI-14 map to Phase 6 and are out of scope here.

| Requirement | Source Plan | Status | Evidence |
|-------------|-------------|--------|----------|
| UI-01 | 05-02, 05-09 | SATISFIED | Runtime probe: unknown and NUL and over-long paths return the index; `/api/zz` 404 |
| UI-02 | 05-03, 05-05, 05-10 | SATISFIED (dot recovery human) | Header, status tests, load banner on watchlist failure |
| UI-03 | 05-03, 05-04 | SATISFIED | 120-point cap, sparkline per row |
| UI-04 | 05-03, 05-04 | SATISFIED in logic; fade timing human | `flash.ts`, CSS transition |
| UI-05 | 05-07 | SATISFIED | MainChart and selection |
| UI-06 | 05-03, 05-06 | SATISFIED in data; geometry human | Heatmap Treemap |
| UI-07 | 05-06 | SATISFIED | PnlChart with $10,000 baseline |
| UI-08 | 05-07 | SATISFIED | PositionsTable |
| UI-09 | 05-03, 05-05 | SATISFIED | TradeBar, no confirmation dialog |
| UI-10 | 05-03, 05-05, 05-10 | SATISFIED | `reset()` plus reset-specific failure banner and retry |
| UI-11 | 05-05 | SATISFIED | `marketClosed === true` only |
| UI-12 | 05-01, 05-08 | SATISFIED in source; layout human | Theme tokens, Tailwind, `lg:` grid; 05-UI-REVIEW.md lists spec deviations as non-blocking |
| TEST-03 | 05-01, 05-03 | SATISFIED | Flash, portfolio and heatmap tests pass |

No orphaned Phase 5 requirements.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `frontend/app/page.tsx` | 116-120 | Reset banner takes precedence over the load banner; a concurrent load error is hidden while the reset banner shows | Warning (review WR-02 residual) | wrong banner while both fail; not a goal blocker |
| `frontend/app/page.tsx` | 110 | `onReply={refresh}` (chat) does not clear `resetFailed`; only trade, add and remove do | Warning (review WR-02 residual) | a stale reset banner can survive a successful chat action |
| `frontend/app/page.tsx` | 21-149 | 110-line component (review WR-04) | Info | maintainability |
| `backend/app/frontend.py` | 42-44 | Missing assets answer 200 HTML (review IN-02 / IN-06) | Info | follows the spec wording ("unknown non-`/api` path returns index.html") |
| `backend/tests/api/test_frontend.py` | 130-137 | Over-long OSError case monkeypatches `Path.resolve`; on Windows the parametrised long-path cases pass without raising | Info | the real Linux behaviour is covered by the runtime probe above, not by the test alone |
| `planning/.../05-REVIEW-DISPOSITION.md` | - | WR-01, WR-02, IN-01 still recorded as `open` although the code fixes landed | Info | record is stale; not edited by this verifier |

No TBD, FIXME or XXX markers in the files changed by fbf4f53 and d51f5ca. Review dispositions for WR-04, IN-03, IN-04, IN-05 remain open and are not goal blockers.

### Human Verification Required

Eight browser or live checks cannot be run by an agent, and three behavior-unverified sub-truths sit with them:

1. **Open the dashboard in a browser** via `http://localhost:8000` (podman or `uvicorn` with `STATIC_DIR=frontend/out`). Expected: dark terminal, ten tickers streaming, header shows cash $10,000 and a live Total, dot green.
2. **Live NUL, API and over-long path curls** against the running server: `curl --path-as-is -s -o /dev/null -w '%{http_code}' http://localhost:8000/%00`, the same under `/api/%00`, and an over-long path. Expected: 200, 404 for `/api/%00`, 200 for the over-long path.
3. **Reset and Retry with a failing backend**: stop the backend after page load, click Reset, restart, click Retry. Expected: "Could not reset your portfolio." banner, then Retry repeats the reset and clears it. Also force a `/api/watchlist` failure to see the load banner.
4. **Layout at 375, 768 and 1440 px.** Expected: two columns at 1440 without page scroll; stacked single column at 768 and 375 without horizontal scroll.
5. **Click a watchlist row and a positions row.** Expected: main chart switches; P&L and main chart Y-axes align; positions header is sticky.
6. **Tab through the page.** Expected: visible primary focus ring on Reset, watchlist rows, remove buttons, Add, trade inputs, Buy, Sell and Retry.
7. **End-to-end trade flow in a browser:** buy 2 AAPL, wait 30 s, sell, then Reset. Expected: cash, positions, heatmap and P&L chart update; Reset returns $10,000, no positions, ten default tickers, AAPL selected.
8. **Dev server (`npm run dev`) SSE through the `/api` rewrite.** Expected: events arrive unbuffered (`compress: false`).

Behavior-unverified sub-truths (also in `behavior_unverified_items`):

9. **Price flash fade (about 500 ms)**, including reduced motion. Expected: tint at once, fades over about 500 ms; with reduced motion, no animation.
10. **Connection dot recovery** with a real backend restart. Expected: yellow, then red after 5 s or on a closed source, then green on recovery.
11. **Heatmap geometry in a real browser.** Expected: rectangles proportional to market value, green above cost and red below, labels only on cells over 56 px wide and 32 px tall.

### Gaps Summary

No code gaps remain. The previous blocking gap (over-long path returning 500) is closed, shown by the runtime probe in the Linux image. The remaining items are browser-only checks listed above and three non-blocking warnings: the reset banner masks a concurrent load error, a chat action does not clear the reset banner, and the review disposition file is stale. Once the human checks pass, the phase can be marked complete.

---

_Verified: 2026-11-23_
_Verifier: Claude (gsd-verifier)_
