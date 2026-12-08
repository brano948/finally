# Milestones

## v1.0 MVP (Shipped: 2026-12-08)

**Phases completed:** 7 phases, 33 plans, 60 tasks

**Key accomplishments:**
- Python 3.12 pinned for uv, unused LLM SDK removed with no framework version moved, and the SQLite layer hardened with an autocommit connection, a rolling-back seed and user_id on all six tables, proven by 11 database tests (200 total).
- Ten health and lifespan tests prove the Phase 1 startup contract, including a failed-start path whose test fails when the database close is removed; the full gate passes at 209 tests with a live uvicorn smoke run.
- POST /api/portfolio/trade fills market orders at the cache price through one shared execute_trade function, with a contract error body, Massive failure mapping, tracked-set re-sync and a snapshot after each committed trade.
- GET /api/portfolio and GET /api/portfolio/history wired to the shared valuation helper, with hand-calculated loss-scenario tests and a 24 hour window bounded in SQL.
- A snapshot task wired into the FastAPI lifespan records a portfolio row at startup and every 30 seconds, and shutdown cancels it before the market source stops and the database closes.
- CR-01 closed: no portfolio snapshot is written while a held ticker is unpriced, and value_position raises market_unavailable (502 over HTTP) instead of presenting avg_cost as a live price.
- The trade's snapshot now commits or rolls back with the trade, a zero cached price can no longer create a zero-cost position, and unhandled exceptions return the contract 500 body with the traceback logged server-side.
- GET /api/stream/prices served by mounting the existing SSE router in create_app, with the cache and simulator built there instead of in the lifespan; proven in-process and on a live uvicorn at port 8001.
- The mounted stream is proven to follow watchlist plus open positions through the REST routes, and the Massive 60 second market_closed rule is pinned on the real cache clock.
- Root .gitignore anchored so frontend/lib is tracked, Vitest config moved to ESM .mts, boilerplate removed, and the frontend scaffold committed as one baseline commit (0a99d5d).
- EventSource connection state machine with pure nextStatus and two timers, plus flash, portfolio math and error-copy helpers, all unit tested (34 frontend tests passing).
- Watchlist with numeric-change price flash (100 ms, 500 ms under reduced motion), keyboard rows, loading and empty states, inline add and remove errors and a pinned Add form, plus a 96 px sparkline.
- Heatmap and P&L chart now draw from pure mappers (toHeatCells, toPnlPoints) with the lib/portfolio colour and weight, a Start $10,000 reference line, a 64 px whole-dollar axis and UI-SPEC empty states.
- Positions table built from a pure toPositionRows mapper with signed P&L tone and row selection, plus a selected-ticker main chart on a 64 px axis with both placeholders.
- A two-column desktop grid that collapses to one stacked column below lg, Panel chrome at px-4 with a semibold title, `compress: false` for the dev SSE rewrite, and a clean production static export. One acceptance criterion (identical file names across two builds) is not met as literally written.
- page_for in the static fallback returns the index for any path containing a NUL character, closing the GET /%00 500 error (gap 1, WR-01), proven red then green.
- refresh now raises the load banner when either the watchlist or the portfolio request rejects, and a failed reset shows its own Could not reset your portfolio. banner whose Retry repeats the reset, proven red then green (gap 2, WR-02, WR-03).
- POST and GET /api/chat on the deterministic mock path: shared-service action runner with per-action capture, one-block history storage, a chat lock, the 20-message context builder, and a 503 that names missing ANTHROPIC variables without echoing values.
- anthropic 2.12.0 behind LLM_MOCK: a native, forced-tool, JSON-text strategy chain over one explicitly configured AsyncAnthropic, with every failure class mapped to a fixed 503 and every branch proven offline over httpx2.MockTransport.
- The real gateway accepts the SDK's Bearer token and output_config: native structured output won on every successful chat in 2 to 3 seconds, "buy 2 MSFT" executed through the shared trade service, and a bad token gave 503 after exactly one gateway request.
- ChatPanel rewritten from the scaffold: history on mount and on resetKey change, single-flight send, inline executed and failed action lines, a verbatim error region for the missing-token 503, and a collapse toggle, proven by 12 mocked-api Vitest tests.
- ChatPanel docked beside the Phase 5 dashboard at xl and stacked last below it, with resetKey on Reset, refresh after a reply, and a dev-only 180 s proxy timeout.

---
