# Requirements: FinAlly

**Defined:** 2026-11-18
**Core Value:** A user opens `http://localhost:8000` and immediately sees live-streaming prices, a $10k portfolio they can trade instantly, and an AI assistant that can execute trades through natural language. All of it runs from one container with no login.

## Validated

Already built and tested. Not v1 work and not mapped to a phase.

- ✓ Market data layer: `MarketDataSource` interface, GBM simulator (correlated moves, random events, ~500 ms ticks), Massive REST poller, shared `PriceCache`, `create_market_data_source` factory, SSE payload helpers (`backend/app/market/`; see `planning/MARKET_DATA_SUMMARY.md`)

## v1 Requirements

Requirements for the FinAlly build. Each maps to exactly one roadmap phase. Source: `planning/PLAN.md`.

### Foundation

- [x] **FOUND-01**: Backend is a `uv` project (`backend/pyproject.toml` with committed `uv.lock`) on Python 3.12; the app runs with `uv run` and dependencies are added with `uv add`
- [x] **FOUND-02**: `GET /api/health` returns HTTP 200 with JSON body `{"status": "ok"}`
- [x] **FOUND-03**: The SQLite path is configurable: `db/finally.db` for local runs, `/app/db/finally.db` in the container
- [x] **FOUND-04**: The FastAPI lifespan creates the price cache and starts the market data source (Massive when `MASSIVE_API_KEY` is non-empty, simulator otherwise), tracking the watchlist tickers; the startup log names the active source
- [x] **FOUND-05**: On shutdown the snapshot task is cancelled and awaited before the market source stops and the database closes

### Database

- [x] **DB-01**: On startup the backend creates any missing tables (`users_profile`, `watchlist`, `positions`, `trades`, `portfolio_snapshots`, `chat_messages`) in the SQLite file, with no separate migration step
- [x] **DB-02**: On an empty database the backend seeds one `users_profile` row (`id="default"`, `cash_balance=10000.0`) and ten `watchlist` rows: AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX
- [x] **DB-03**: Restarting against an existing database does not re-seed or duplicate rows
- [x] **DB-04**: Every table has a `user_id` column defaulting to `"default"`; `watchlist` and `positions` have UNIQUE `(user_id, ticker)`; code reads the user only through the `DEFAULT_USER` constant
- [x] **DB-05**: All writes go through one write lock on the shared SQLite connection

### Error Contract

- [x] **API-01**: Every error response has the JSON body `{"error": "<code>", "detail": "<text>"}`
- [x] **API-02**: Error codes map to HTTP status: `invalid_ticker`, `invalid_quantity`, `invalid_request` (malformed body), `insufficient_cash`, `insufficient_shares`, `duplicate_watchlist`, `not_in_watchlist` return 400; `unknown_ticker` returns 404; `market_unavailable` (Massive upstream failure) returns 502; `chat_unavailable` returns 503

### Trading

- [x] **TRADE-01**: `POST /api/portfolio/trade` with `{ticker, quantity, side}` (`side` is `buy` or `sell`) fills immediately at the current cache price (market order) and returns the executed trade
- [x] **TRADE-02**: The ticker is trimmed and uppercased at the API boundary and must be 1-5 characters from A-Z, `.` or `-`; otherwise 400 `invalid_ticker`
- [x] **TRADE-03**: Quantity must be greater than 0 and is stored rounded to 4 decimals; otherwise 400 `invalid_quantity`
- [x] **TRADE-04**: A buy costing more than available cash is rejected with 400 `insufficient_cash` and changes no cash, position or trade rows
- [x] **TRADE-05**: A sell of more shares than held, including any sell with no position, is rejected with 400 `insufficient_shares`; short selling is never possible
- [x] **TRADE-06**: A buy sets `avg_cost` to the quantity-weighted average of old and new cost; a sell leaves `avg_cost` unchanged
- [x] **TRADE-07**: A sell of the entire held quantity deletes the position row
- [x] **TRADE-08**: Each trade's cash update, position upsert and trade insert run in one transaction under the write lock, so a failure part-way leaves no partial trade
- [x] **TRADE-09**: Any ticker with a price can be traded, not only watchlist tickers; with Massive, a ticker with no quote is rejected with 404 `unknown_ticker`
- [x] **TRADE-10**: REST trades and LLM-driven trades call the same `execute_trade` service function

### Portfolio

- [x] **PORT-01**: `GET /api/portfolio` returns `cash_balance`, `total_value`, total unrealized P&L and a positions list; each position has `ticker`, `quantity`, `avg_cost`, `current_price`, `unrealized_pnl` and `pct_change`
- [x] **PORT-02**: `total_value = cash + sum(quantity × current_price)`; `unrealized_pnl = (current_price - avg_cost) × quantity`; `pct_change = (current_price - avg_cost) / avg_cost`
- [x] **PORT-03**: `GET /api/portfolio/history` returns portfolio snapshots from the last 24 hours as `{total_value, recorded_at}` items, oldest first

### Snapshots

- [x] **SNAP-01**: A background task writes a `portfolio_snapshots` row every 30 seconds
- [x] **SNAP-02**: A snapshot is also written immediately after each executed trade

### Watchlist

- [x] **WATCH-01**: `GET /api/watchlist` returns the watchlist tickers, each with its latest price and daily change %
- [x] **WATCH-02**: `POST /api/watchlist` with `{ticker}` validates the ticker (TRADE-02 rules; Massive lookup per TRADE-09) and adds it to the watchlist
- [x] **WATCH-03**: Adding a ticker already on the watchlist returns 400 `duplicate_watchlist`
- [x] **WATCH-04**: `DELETE /api/watchlist/{ticker}` removes the ticker; removing a ticker not on the watchlist returns 400 `not_in_watchlist`
- [x] **WATCH-05**: Removing a watchlist ticker that has an open position keeps the position and keeps its price streaming
- [x] **WATCH-06**: Removing a ticker with no open position stops tracking it, so its price leaves the cache
- [x] **WATCH-07**: REST and LLM watchlist changes call the same watchlist service function

### Reset

- [x] **RESET-01**: `POST /api/portfolio/reset` sets cash to `10000.0` and deletes all positions, trades and portfolio snapshots
- [x] **RESET-02**: Reset restores the ten default watchlist tickers (removing any others) and updates price tracking to match

### Live Prices (SSE)

- [x] **SSE-01**: `GET /api/stream/prices` streams `text/event-stream` with one batched JSON event about every 500 ms; the `prices` object covers every watchlist ticker and every open position
- [x] **SSE-02**: Each ticker entry includes `price`, `previous_price`, `timestamp`, `direction` (`up`, `down` or `flat`) and `daily_change_percent` (the existing `PriceUpdate.to_dict()` shape, which also carries `baseline`, `change` and `change_percent`)
- [x] **SSE-03**: Each event includes `market_closed`: always `false` for the simulator; for Massive, `true` only when no price has changed for more than 60 seconds

### Frontend

- [x] **UI-01**: FastAPI serves the Next.js static export at `/` on port 8000; any unknown non-`/api` path returns `index.html`
- [x] **UI-02**: The header shows live total portfolio value, cash balance and a connection dot: green (connected), yellow (reconnecting), red (disconnected)
- [x] **UI-03**: The watchlist grid shows each ticker's price, daily change % and a sparkline built from SSE ticks since page load, capped at 120 points per ticker
- [x] **UI-04**: A price cell flashes green on an uptick and red on a downtick, fading over about 500 ms via a CSS transition
- [x] **UI-05**: Clicking a watchlist ticker shows it in the main chart area as a larger price-over-time chart
- [x] **UI-06**: The portfolio heatmap is a Recharts treemap: rectangles sized by portfolio weight, colored green for unrealized profit and red for loss, using P&L % versus average cost
- [x] **UI-07**: The P&L chart plots total portfolio value from `/api/portfolio/history`, with the starting $10,000 as baseline
- [x] **UI-08**: The positions table shows ticker, quantity, avg cost, current price, unrealized P&L and % change for every position
- [x] **UI-09**: The trade bar takes a ticker, a quantity and Buy or Sell buttons; a click executes a market order immediately with no confirmation dialog, and the portfolio panels update
- [x] **UI-10**: A single Reset action calls `POST /api/portfolio/reset` and refreshes the panels to the default state
- [x] **UI-11**: A "market closed" label appears only while `market_closed` is true
- [x] **UI-12**: The page uses a dark terminal theme: backgrounds near `#0d1117` or `#1a1a2e`, muted gray borders, accent `#ecad0a`, blue `#209dd7`, purple `#753991` on submit buttons; styled with Tailwind; optimized for wide screens and usable on tablet
- [x] **UI-13**: The AI chat panel is a docked, collapsible sidebar with a message input, scrolling history loaded from `GET /api/chat` on page load, a loading indicator while waiting, and inline confirmations for executed and failed trades and watchlist changes
- [x] **UI-14**: When the chat token is missing, the chat panel shows a clear error that names the missing token; the rest of the app keeps working

### Chat

- [x] **CHAT-01**: `POST /api/chat` with `{message}` returns `{message, actions}`, where `actions` is `{trades: [...], watchlist_changes: [...]}`
- [x] **CHAT-02**: `GET /api/chat` returns stored history as a list of `{id, role, content, actions, created_at}`, oldest first
- [x] **CHAT-03**: Each chat request sends the LLM the portfolio context (cash, positions with P&L, watchlist with live prices, total value) and the last 20 stored messages, plus the new message
- [x] **CHAT-04**: Trades in the reply execute automatically with no confirmation and fill at the server's cache price (the LLM supplies no price); each trade is attempted on its own and reported `executed` or `failed` with its error text
- [x] **CHAT-05**: A watchlist add of a ticker already on the watchlist, or a remove of one not on it, is reported `failed` with an error and does not fail the whole reply
- [x] **CHAT-06**: The user message (actions `null`) and the assistant message (with its actions JSON) are stored in `chat_messages`
- [x] **CHAT-07**: With `LLM_MOCK=true`, matching is case-insensitive and in this order: a message containing "buy" returns a buy of 1 AAPL; otherwise a message containing the whole word "add" followed by a ticker-shaped token (1-5 characters from A-Z, `.`, `-`) returns a watchlist add of that token uppercased; any other message returns a fixed text reply
- [x] **CHAT-08**: A portfolio reset clears the chat history

### LLM

- [x] **LLM-01**: With `LLM_MOCK` not `true`, the backend calls the Anthropic Python SDK configured from `.env` (`ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_BASE_URL`), passing `ANTHROPIC_MODEL` as `model`; no model, endpoint or token is hardcoded
- [x] **LLM-02**: Structured output is requested through a fallback chain: native SDK structured output, then a forced tool call, then JSON parsed from text with one retry; the chain stops at the first strategy that yields a valid reply, and the strategy that succeeded is logged
- [x] **LLM-03**: An authentication error (401 or 403) from the gateway fails immediately with 503 `chat_unavailable` and a detail message, without trying the remaining strategies
- [x] **LLM-04**: If `ANTHROPIC_AUTH_TOKEN` is missing and `LLM_MOCK` is not `true`, the app still starts; `POST /api/chat` returns 503 `chat_unavailable` with a detail that says the token is missing; trading and watchlist endpoints keep working
- [x] **LLM-05**: The reply parser accepts any valid reply (`message` required; `trades` and `watchlist_changes` optional, default empty); a malformed reply that still fails after the retry returns 503 `chat_unavailable` and executes no trades

### Deployment

- [x] **DEPLOY-01**: A multi-stage `Containerfile`: Node 22 builds the Next.js static export; Python 3.12 slim installs from `uv.lock` and runs uvicorn with exactly one worker on port 8000
- [x] **DEPLOY-02**: The SQLite database persists in the named volume `finally-data` mounted at `/app/db`; data survives container stop and restart
- [x] **DEPLOY-03**: `scripts/start_mac.sh` and `scripts/start_windows.ps1` build the image when it is absent or when `--build` / `-Build` is passed, run the container with the volume, port 8000 and `--env-file .env`, print the URL, and open a browser only with `--open` / `-Open`
- [x] **DEPLOY-04**: `scripts/stop_mac.sh` and `scripts/stop_windows.ps1` stop and remove the container, keep the volume, and succeed when no container is running
- [x] **DEPLOY-05**: Node 22 and Python 3.12 are pinned; `uv.lock` and `package-lock.json` are committed
- [x] **DEPLOY-06**: On Windows, `http://localhost:8000` reaches the running container; if the Podman WSL port forward cannot be made to work, the README documents a verified workaround
- [x] **DEPLOY-07**: The README documents the one-command run, the Windows note, and local development (Next.js rewrite proxying `/api` to `localhost:8000`), kept concise

### Testing

- [x] **TEST-01**: `uv run --extra dev pytest` and `uv run --extra dev ruff check app/ tests/` pass; the suite includes a health route test and a fresh-database seed test
- [x] **TEST-02**: Portfolio unit tests cover buy and sell math, weighted average cost, full and partial sells, oversell, insufficient cash, and sell at a loss
- [x] **TEST-03**: Frontend tests cover the price-flash trigger on a price change and the portfolio calculations (heatmap percentages and totals)
- [x] **TEST-04**: Backend tests cover LLM reply parsing for valid schema shapes and malformed responses, and trade validation within the chat flow
- [x] **TEST-05**: Playwright E2E, run from the host against the container started by `test/e2e-containers.mjs` with `LLM_MOCK=true`, checks fresh start: ten default tickers stream and cash shows $10,000
- [x] **TEST-06**: E2E checks that adding and removing a watchlist ticker works, and that a buy and a sell update cash, positions, heatmap and P&L chart
- [x] **TEST-07**: E2E checks that removing a watchlist ticker that holds a position keeps its price streaming, and that reset restores $10,000, empty positions and the default watchlist
- [x] **TEST-08**: E2E checks mocked chat: a message gets a response and the trade execution appears inline
- [x] **TEST-09**: E2E checks SSE reconnection after a dropped connection, and the missing-token case (chat error shown, rest of app works) run with `LLM_MOCK=false` and no `ANTHROPIC_*` variables

## v2 Requirements

Deferred to a future release. Not in the current roadmap.

- **HIST-01**: Portfolio snapshots older than 24 hours are pruned on a schedule (the history endpoint already filters to 24 hours; the table grows without bound today). Candidate from the codebase concerns map, not in PLAN.md.

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| Authentication and multi-user support | Single user by design; the schema keeps `user_id` for later |
| Limit orders, order book, fees, partial fills | Market orders only keep portfolio math simple |
| Short selling | Positions are long only (see TRADE-05) |
| Trade confirmation dialogs | Trades execute instantly by design; the money is simulated |
| WebSockets | SSE one-way push is enough |
| Token-by-token LLM streaming | Full JSON reply plus a loading indicator is enough |
| Postgres or other database servers | SQLite is self-contained and needs no server |
| Root compose file for production | Single `podman run` via the start scripts |
| Massive WebSocket feed | REST polling works on all tiers and is simpler |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| FOUND-01 | Phase 1 | Complete |
| FOUND-02 | Phase 1 | Complete |
| FOUND-03 | Phase 1 | Complete |
| FOUND-04 | Phase 1 | Complete |
| FOUND-05 | Phase 2 | Complete |
| DB-01 | Phase 1 | Complete |
| DB-02 | Phase 1 | Complete |
| DB-03 | Phase 1 | Complete |
| DB-04 | Phase 1 | Complete |
| DB-05 | Phase 1 | Complete |
| API-01 | Phase 2 | Complete |
| API-02 | Phase 2 | Complete |
| TRADE-01 | Phase 2 | Complete |
| TRADE-02 | Phase 2 | Complete |
| TRADE-03 | Phase 2 | Complete |
| TRADE-04 | Phase 2 | Complete |
| TRADE-05 | Phase 2 | Complete |
| TRADE-06 | Phase 2 | Complete |
| TRADE-07 | Phase 2 | Complete |
| TRADE-08 | Phase 2 | Complete |
| TRADE-09 | Phase 2 | Complete |
| TRADE-10 | Phase 2 | Complete |
| PORT-01 | Phase 2 | Complete |
| PORT-02 | Phase 2 | Complete |
| PORT-03 | Phase 2 | Complete |
| SNAP-01 | Phase 2 | Complete |
| SNAP-02 | Phase 2 | Complete |
| WATCH-01 | Phase 3 | Complete |
| WATCH-02 | Phase 3 | Complete |
| WATCH-03 | Phase 3 | Complete |
| WATCH-04 | Phase 3 | Complete |
| WATCH-05 | Phase 3 | Complete |
| WATCH-06 | Phase 3 | Complete |
| WATCH-07 | Phase 3 | Complete |
| RESET-01 | Phase 3 | Complete |
| RESET-02 | Phase 3 | Complete |
| SSE-01 | Phase 4 | Complete |
| SSE-02 | Phase 4 | Complete |
| SSE-03 | Phase 4 | Complete |
| UI-01 | Phase 5 | Complete |
| UI-02 | Phase 5 | Complete |
| UI-03 | Phase 5 | Complete |
| UI-04 | Phase 5 | Complete |
| UI-05 | Phase 5 | Complete |
| UI-06 | Phase 5 | Complete |
| UI-07 | Phase 5 | Complete |
| UI-08 | Phase 5 | Complete |
| UI-09 | Phase 5 | Complete |
| UI-10 | Phase 5 | Complete |
| UI-11 | Phase 5 | Complete |
| UI-12 | Phase 5 | Complete |
| UI-13 | Phase 6 | Complete |
| UI-14 | Phase 6 | Complete |
| CHAT-01 | Phase 6 | Complete |
| CHAT-02 | Phase 6 | Complete |
| CHAT-03 | Phase 6 | Complete |
| CHAT-04 | Phase 6 | Complete |
| CHAT-05 | Phase 6 | Complete |
| CHAT-06 | Phase 6 | Complete |
| CHAT-07 | Phase 6 | Complete |
| CHAT-08 | Phase 3 | Complete |
| LLM-01 | Phase 6 | Complete |
| LLM-02 | Phase 6 | Complete |
| LLM-03 | Phase 6 | Complete |
| LLM-04 | Phase 6 | Complete |
| LLM-05 | Phase 6 | Complete |
| DEPLOY-01 | Phase 7 | Complete |
| DEPLOY-02 | Phase 7 | Complete |
| DEPLOY-03 | Phase 7 | Complete |
| DEPLOY-04 | Phase 7 | Complete |
| DEPLOY-05 | Phase 7 | Complete |
| DEPLOY-06 | Phase 7 | Complete |
| DEPLOY-07 | Phase 7 | Complete |
| TEST-01 | Phase 1 | Complete |
| TEST-02 | Phase 2 | Complete |
| TEST-03 | Phase 5 | Complete |
| TEST-04 | Phase 6 | Complete |
| TEST-05 | Phase 7 | Complete |
| TEST-06 | Phase 7 | Complete |
| TEST-07 | Phase 7 | Complete |
| TEST-08 | Phase 7 | Complete |
| TEST-09 | Phase 7 | Complete |

**Coverage:**
- v1 requirements: 82 total
- Mapped to phases: 82
- Unmapped: 0

---
*Requirements defined: 2026-11-18*
*Last updated: 2026-11-18 after roadmap creation*
