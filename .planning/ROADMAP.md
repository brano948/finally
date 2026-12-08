# Roadmap: FinAlly

## Overview

FinAlly is rebuilt from `planning/PLAN.md` on top of the existing, validated market data layer (`backend/app/market/`). The build follows the spec's implementation order: a backend skeleton that creates and seeds SQLite, then the portfolio and trade service, then the watchlist and reset, then the live SSE stream. The frontend terminal comes next, then the AI chat (mock mode first, then the real gateway), and finally the container, start/stop scripts and Playwright E2E. Each phase ends with something a person can run and observe, and every phase is validated before the next one starts. An uncommitted earlier implementation exists in the working tree; plans may consult it but must not assume it is correct.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [x] **Phase 1: Backend Skeleton and Database** - FastAPI app on uv that creates and seeds SQLite at startup and reports healthy (completed 2026-11-18)
- [x] **Phase 2: Portfolio, Trading and Snapshots** - Market-order trades, portfolio valuation, value history and the 30-second snapshot task (completed 2026-11-19)
- [x] **Phase 3: Watchlist and Reset** - Add, remove and list watchlist tickers with price tracking, and one-call portfolio reset
- [x] **Phase 4: Live Price Stream** - `GET /api/stream/prices` SSE wired to the price cache for the watchlist and open positions (completed 2026-11-20)
- [ ] **Phase 5: Trading Terminal Frontend** - Static Next.js terminal served by FastAPI: header, watchlist, charts, heatmap, positions, trade bar, reset
- [ ] **Phase 6: AI Chat** - Chat panel and `/api/chat`: mock mode first, then the real Anthropic gateway with the structured-output fallback chain
- [ ] **Phase 7: Container, Scripts and E2E** - Multi-stage Containerfile, start/stop scripts, named volume, README and Playwright E2E suite

## Phase Details

### Phase 1: Backend Skeleton and Database
**Goal**: A runnable FastAPI backend that creates and seeds its SQLite database on first start, starts the market data source, and reports healthy
**Depends on**: Nothing (first phase); builds on the validated market data layer
**Requirements**: FOUND-01, FOUND-02, FOUND-03, FOUND-04, DB-01, DB-02, DB-03, DB-04, DB-05, TEST-01
**Success Criteria** (what must be TRUE):
  1. `uv run` starts the app with no manual setup, `GET /api/health` returns 200 with `{"status": "ok"}`, and the startup log names the active market source (simulator, or Massive when `MASSIVE_API_KEY` is set)
  2. Starting with no `db/finally.db` creates the file with all six tables, one profile holding $10,000, and the ten default watchlist tickers; restarting against the same file leaves every row count unchanged
  3. The database itself rejects a second `watchlist` or `positions` row for the same `(user_id, ticker)`, and every table carries `user_id` defaulting to `"default"`
  4. `uv run --extra dev pytest` and `uv run --extra dev ruff check app/ tests/` pass, including a health route test, a fresh-database seed test, and the existing market data tests
**Plans**: 3/3 plans complete

Plans:
**Wave 1**
- [x] 01-01-PLAN.md - Trim the brownfield app to health and lifespan, move Phase 2-6 code to prior-impl/, extract the health test

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 01-02-PLAN.md - Pin Python 3.12, drop the unused LLM SDK, add database tests, harden autocommit, seed rollback and a user_id column on every table including users_profile

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 01-03-PLAN.md - Lifespan, startup log, DB_PATH, failed-start and Massive-key logging tests, backend README, final gate with a live uvicorn run

### Phase 2: Portfolio, Trading and Snapshots
**Goal**: A user can buy and sell at the current price through the REST API and read an accurate portfolio and value history
**Depends on**: Phase 1
**Requirements**: FOUND-05, API-01, API-02, TRADE-01, TRADE-02, TRADE-03, TRADE-04, TRADE-05, TRADE-06, TRADE-07, TRADE-08, TRADE-09, TRADE-10, PORT-01, PORT-02, PORT-03, SNAP-01, SNAP-02, TEST-02
**Success Criteria** (what must be TRUE):
  1. `POST /api/portfolio/trade` buying AAPL lowers cash by quantity times the cache price and creates a position; a second buy at a different price sets `avg_cost` to the weighted average; a partial sell keeps `avg_cost`; selling the whole position deletes the row
  2. A buy larger than cash returns 400 `insufficient_cash`, and a sell of more than held (or with no position) returns 400 `insufficient_shares`; each rejection has the `{"error", "detail"}` body and leaves cash, positions and trades unchanged
  3. A padded lowercase ticker (` aapl `) is accepted as AAPL, a malformed ticker returns 400 `invalid_ticker`, quantity 0 or negative returns 400 `invalid_quantity`, and quantity 1.23456 is stored as 1.2346; an off-watchlist ticker with a price can be traded, and (Massive source) a ticker with no quote returns 404 `unknown_ticker` while an upstream failure returns 502 `market_unavailable`
  4. `GET /api/portfolio` returns cash, total value (cash plus the sum of quantity times price), total unrealized P&L, and per-position `ticker`, `quantity`, `avg_cost`, `current_price`, `unrealized_pnl` and `pct_change` that match a hand calculation, including a sale at a loss
  5. `GET /api/portfolio/history` returns the last 24 hours of snapshots oldest first, a new snapshot appears right after each trade and about every 30 seconds without trading, and stopping the server while the snapshot task runs exits cleanly
**Plans**: 5/5 plans complete
**Wave 1**
- [x] 02-01-PLAN.md
- [x] 02-04-PLAN.md - Gap closure CR-01: skip snapshots while a held ticker is unpriced; value_position raises instead of using avg_cost

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 02-02-PLAN.md
- [x] 02-05-PLAN.md - Gap closure WR-01, WR-02, WR-03: trade snapshot in the trade transaction; reject zero fill price; contract 500 for unhandled errors

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 02-03-PLAN.md

**Cross-cutting constraints:** <!-- gsd:generated -->
- Deferred review items WR-04, WR-05, WR-06, IN-01 to IN-10 stay unchanged by this plan (see the deferred ledger in the objective)

### Phase 3: Watchlist and Reset
**Goal**: A user can manage the watchlist, with prices tracked correctly, and reset the account to its starting state in one call
**Depends on**: Phase 2
**Requirements**: WATCH-01, WATCH-02, WATCH-03, WATCH-04, WATCH-05, WATCH-06, WATCH-07, RESET-01, RESET-02, CHAT-08
**Success Criteria** (what must be TRUE):
  1. `GET /api/watchlist` lists the ten default tickers, each with its latest price and daily change %
  2. `POST /api/watchlist` adds a valid new ticker (it then appears with a price), a repeat add returns 400 `duplicate_watchlist`, a malformed ticker returns 400 `invalid_ticker`, and `DELETE /api/watchlist/{ticker}` removes a ticker or returns 400 `not_in_watchlist`; add and remove each go through one service function that the chat flow will reuse
  3. After removing a watchlist ticker that has an open position, the position remains and `GET /api/portfolio` still shows a live price for it; removing a ticker with no position stops tracking it, so its price leaves the cache
  4. Given some trades, an extra watchlist ticker, and a `chat_messages` row inserted directly in the database (chat endpoints arrive in Phase 6), `POST /api/portfolio/reset` returns cash to $10,000 and leaves no positions, trades, snapshots or chat messages, and the watchlist is exactly the ten defaults with price tracking matching
**Plans**: 2/2 plans executed
- [x] 03-01-PLAN.md
- [x] 03-02-PLAN.md

### Phase 4: Live Price Stream
**Goal**: Clients receive live prices for the watchlist and open positions over a single SSE connection
**Depends on**: Phase 3
**Requirements**: SSE-01, SSE-02, SSE-03
**Success Criteria** (what must be TRUE):
  1. `curl -N http://localhost:8000/api/stream/prices` prints a batched `data:` event about every 500 ms whose `prices` object covers all ten default tickers
  2. Every ticker entry carries `price`, `previous_price`, `timestamp`, `direction` and `daily_change_percent`, and each event carries `market_closed`, which stays `false` on the simulator
  3. A held ticker removed from the watchlist, and an off-watchlist ticker that was traded, keep appearing in the stream; a removed ticker with no position disappears from it
  4. With a stale Massive source (test clock), `market_closed` becomes `true` only after no price has changed for more than 60 seconds
**Plans**: 2/2 plans complete

Plans:
**Wave 1**
- [x] 04-01-PLAN.md - Mount the stream router in create_app (cache and source on app.state), prove the first batched event in-process and with a live curl on port 8001, README stream note

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 04-02-PLAN.md - Tracked-set behaviour through the mounted stream, and the 60 second Massive market_closed boundary with the real cache clock

### Phase 5: Trading Terminal Frontend
**Goal**: A user opens `http://localhost:8000` and sees a dark, data-dense terminal with live prices that they can trade from, without any chat yet
**Depends on**: Phase 4
**Requirements**: UI-01, UI-02, UI-03, UI-04, UI-05, UI-06, UI-07, UI-08, UI-09, UI-10, UI-11, UI-12, TEST-03
**Success Criteria** (what must be TRUE):
  1. FastAPI serves the Next.js static export at `/` (an unknown non-`/api` path returns the same page), showing a dark themed header with live total value, cash $10,000, and a connection dot that is green, turns yellow or red when the stream drops, and returns to green when it recovers
  2. The watchlist shows the ten tickers with price and daily change %; a price cell flashes green on an uptick and red on a downtick, fading in about 500 ms; sparklines fill in progressively and never exceed 120 points; a "market closed" label shows only while `market_closed` is true
  3. Clicking a watchlist ticker shows a larger price-over-time chart for it in the main chart area
  4. Entering AAPL and a quantity and pressing Buy executes with no confirmation dialog: cash falls, a position row appears (ticker, quantity, avg cost, current price, unrealized P&L, % change), a heatmap rectangle appears sized by weight and colored by P&L %, and the P&L chart shows data points from the 30-second and post-trade snapshots; Sell reverses it
  5. The Reset action returns the screen to $10,000, no positions and the default watchlist; frontend tests for the flash trigger and the portfolio calculations pass
**Plans**: 10/10 plans executed

Plans:
**Wave 1**
- [x] 05-01-PLAN.md - Scaffold baseline, vitest config, README (wave 1)
- [x] 05-02-PLAN.md - Backend SPA fallback for the static export (wave 1)
- [x] 05-09-PLAN.md - Gap closure: NUL-byte path guard in the static fallback (wave 1)
- [x] 05-10-PLAN.md - Gap closure: watchlist load error and reset-specific error banner (wave 1)

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 05-03-PLAN.md - Price stream state machine, portfolio math, API errors (wave 2)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 05-04-PLAN.md - Watchlist, sparklines, price flash (wave 3)

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 05-05-PLAN.md - Header, trade bar, load banner, reset, selection (wave 4)

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 05-06-PLAN.md - Heatmap and P&L chart (wave 5)
- [x] 05-07-PLAN.md - Positions table and main chart (wave 5)

**Wave 6** *(blocked on Wave 5 completion)*
- [x] 05-08-PLAN.md - Layout, responsive, production build, final gates (wave 6)

**UI hint**: yes

### Phase 6: AI Chat
**Goal**: A user can talk to FinAlly, which analyzes the portfolio and executes trades and watchlist changes on request, first in deterministic mock mode and then against the real gateway
**Depends on**: Phase 5
**Requirements**: UI-13, UI-14, CHAT-01, CHAT-02, CHAT-03, CHAT-04, CHAT-05, CHAT-06, CHAT-07, LLM-01, LLM-02, LLM-03, LLM-04, LLM-05, TEST-04
**Success Criteria** (what must be TRUE):
  1. With `LLM_MOCK=true`, a message containing "buy" executes a buy of 1 AAPL (even if it also says "add"), "add pypl" adds PYPL to the watchlist, "address" does not trigger an add, and any other message gets the fixed reply; each action appears inline in the chat panel and cash, positions and watchlist update
  2. Refreshing the page reloads the earlier conversation from `GET /api/chat`; the panel docks, collapses and expands, and shows a loading indicator while a reply is pending
  3. A failed action (insufficient cash, duplicate watchlist add) shows inline as failed with its error text without failing the reply, and the other actions in that reply still run; a malformed model reply that still fails after one retry returns 503 `chat_unavailable` and executes nothing (backend tests cover valid and malformed reply parsing and trade validation in the chat flow)
  4. With a valid token and no `LLM_MOCK`, a portfolio question gets a data-driven answer, "buy 2 MSFT" executes through the shared trade service, the log names which strategy succeeded (native structured output, forced tool call, or JSON text), and an auth failure returns 503 `chat_unavailable` immediately without trying the other strategies
  5. With no `ANTHROPIC_AUTH_TOKEN` and `LLM_MOCK` not `true`, the app still starts, the chat panel shows an error that names the missing token, and trading and the watchlist keep working
**Plans**: 6/6 plans executed
- [x] 06-01: Reply schema, mock rules, env-clearing test fixture
- [x] 06-02: POST/GET /api/chat, shared action runner, chat lock, missing-token 503
- [x] 06-03: Anthropic SDK client and three-strategy structured-output chain (checkpoint: package legitimacy)
- [x] 06-04: Live gateway verification (checkpoint: valid token)
- [x] 06-05: ChatPanel rewrite and chat tests
- [x] 06-06: Page wiring, layout test, dev proxy timeout, frontend gates
**UI hint**: yes

### Phase 7: Container, Scripts and E2E
**Goal**: One command runs the whole app in a Podman container with persistent data, and an automated E2E suite proves the key user scenarios
**Depends on**: Phase 6
**Requirements**: DEPLOY-01, DEPLOY-02, DEPLOY-03, DEPLOY-04, DEPLOY-05, DEPLOY-06, DEPLOY-07, TEST-05, TEST-06, TEST-07, TEST-08, TEST-09
**Success Criteria** (what must be TRUE):
  1. Running `scripts/start_mac.sh` or `scripts/start_windows.ps1` builds the image when absent (or with `--build` / `-Build`), starts the container with the `finally-data` volume, port 8000 and `--env-file .env`, prints the URL, and opens a browser only with `--open` / `-Open`; running it twice is safe, and on Windows `http://localhost:8000` works or the README documents a verified workaround
  2. After a trade, stopping with the stop script (which succeeds even when nothing is running) and starting again shows the same cash and positions, because the volume survives; the image uses pinned Node 22 and Python 3.12 with committed `uv.lock` and `package-lock.json`, and runs one uvicorn worker
  3. Playwright run from the host against the containers started by `test/e2e-containers.mjs` with `LLM_MOCK=true` passes: fresh start (ten tickers streaming, $10,000), watchlist add and remove, buy and sell with heatmap and P&L chart updates
  4. The same suite passes for removing a held ticker (price keeps streaming), portfolio reset, mocked chat with the trade shown inline, SSE reconnection after a dropped connection, and the missing-token case (chat error shown, rest of the app works)
  5. The README is concise and covers the one-command run, the Windows note, and local development with the Next.js `/api` rewrite to `localhost:8000`
**Plans**: 5/5 plans executed
- [x] 07-01-PLAN.md
- [x] 07-02-PLAN.md
- [x] 07-03-PLAN.md
- [x] 07-04-PLAN.md
- [x] 07-05-PLAN.md

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3 → 4 → 5 → 6 → 7

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Backend Skeleton and Database | 3/3 | Complete    | 2026-11-18 |
| 2. Portfolio, Trading and Snapshots | 5/5 | Complete    | 2026-11-19 |
| 3. Watchlist and Reset | 2/2 | Complete | 2026-11-19 |
| 4. Live Price Stream | 2/2 | Complete    | 2026-11-20 |
| 5. Trading Terminal Frontend | 10/10 | In Progress | - |
| 6. AI Chat | 6/6 | In Progress | - |
| 7. Container, Scripts and E2E | 5/5 | In Progress | - |
