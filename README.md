# FinAlly - AI Trading Workstation

A Bloomberg-style trading terminal with live streaming prices, a simulated $10k portfolio, and an LLM chat assistant that can analyze positions and execute trades from natural language. Built by coding agents as a capstone for an agentic AI coding course.

## Status

- Done: market data (GBM simulator, Massive API client, shared price cache) in `backend/app/market/`. See `planning/MARKET_DATA_SUMMARY.md`.
- Planned: portfolio and watchlist API, SSE endpoint, frontend, chat, Docker, E2E tests. See `planning/PLAN.md` for the spec and build order.

## Architecture

Single container on port 8000:

- Frontend: Next.js (static export), TypeScript, Tailwind, Recharts
- Backend: FastAPI (Python, `uv`) with SSE price streaming
- Database: SQLite, created and seeded at startup
- AI: Anthropic Python SDK with structured outputs
- Market data: built-in simulator by default, Massive API if a key is set

## Configuration

Copy `.env.example` to `.env`:

| Variable | Description |
|---|---|
| `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_BASE_URL`, `ANTHROPIC_MODEL` | LLM access; required for chat unless `LLM_MOCK=true` |
| `MASSIVE_API_KEY` | Optional; empty uses the simulator |
| `LLM_MOCK` | Default `false`; `true` gives deterministic mock chat replies |

## Run

Requires Docker. Copy `.env.example` to `.env` first.

```bash
scripts/start_mac.sh            # macOS/Linux
scripts\start_windows.ps1       # Windows PowerShell
# flags: --build / -Build (rebuild image), --open / -Open (open browser)
```

The scripts use `docker`, or `podman` automatically when `docker` is not on PATH.

Then open http://localhost:8000 (the port is published on loopback only; `127.0.0.1` is the reliable form on Podman, and `APP_PORT` overrides the host port). Stop with `scripts/stop_mac.sh` or `scripts\stop_windows.ps1`; data persists in the `finally-data` volume.

## Development

- Backend: `cd backend && uv sync --extra dev && uv run pytest`
- Frontend:
  ```bash
  cd frontend && npm install && npm run dev   # http://localhost:3000; /api is proxied to localhost:8000 (run the backend)
  npm test                                    # Vitest unit tests
  npm run build                               # static export to frontend/out, served by FastAPI
  ```
- The image reads `DB_PATH` (`/app/db/finally.db`) and `STATIC_DIR` (`/app/static`); local runs use `db/finally.db`.

## Layout

```
backend/    FastAPI uv project (market data done)
planning/   Plan and agent docs
frontend/   Next.js project (planned)
test/       Playwright E2E tests (planned)
scripts/    Docker start/stop wrappers (planned)
```

## License

MIT. See [LICENSE](LICENSE).
