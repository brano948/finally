# FinAlly - AI Trading Workstation

A Bloomberg-style trading terminal with live streaming prices, a simulated $10k portfolio, and an LLM chat assistant that can analyze positions and execute trades from natural language. Built by coding agents as a capstone for an agentic AI coding course.

## Architecture

Single container on port 8000:

- Frontend: Next.js (static export), TypeScript, Tailwind, Recharts
- Backend: FastAPI (Python, `uv`) with SSE price streaming
- Database: SQLite, created and seeded at startup
- AI: Anthropic Python SDK with structured outputs
- Market data: built-in simulator by default, Massive API if a key is set

## Configuration

Copy `.env.example` to `.env` and fill in the values. Write one NAME=value per line with no quotes and no spaces around the equals sign (Podman's env-file option does not strip quotes). An empty ANTHROPIC value counts as missing: chat reports it is unavailable while the rest of the app works.

| Variable | Description |
|---|---|
| `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_BASE_URL`, `ANTHROPIC_MODEL` | LLM access; required for chat unless `LLM_MOCK=true` |
| `MASSIVE_API_KEY` | Optional; empty uses the simulator |
| `LLM_MOCK` | Default `false`; `true` gives deterministic mock chat replies |

## Run

Podman (needs `.env`):

```bash
scripts/start_mac.sh                  # or: scripts\start_windows.ps1
# flags: --build, --open (PowerShell: -Build, -Open)
# open http://localhost:8000
scripts/stop_mac.sh                   # or: scripts\stop_windows.ps1
# stopping keeps the finally-data volume, so your data persists
```

## Windows

The start script publishes the container on `127.0.0.1:8000` so that `localhost` reaches it through Podman's WSL machine. If PowerShell blocks the script, run `powershell -ExecutionPolicy Bypass -File scripts\start_windows.ps1`.

If http://localhost:8000 does not answer while the container runs, a Windows portproxy rule may hold the port. List the rules with `netsh interface portproxy show v4tov4`. Only if a rule listens on 127.0.0.1 port 8000 and you know it is stale, remove it yourself from an elevated shell with `netsh interface portproxy delete v4tov4 listenport=8000 listenaddress=127.0.0.1`.

Workaround that needs no change to Windows: run the stop script, then `podman run -d --name finally -p 127.0.0.1:18000:8000 -v finally-data:/app/db --env-file .env finally` and open http://localhost:18000. To check the app from inside the container: `podman exec finally python -c "import urllib.request as u; print(u.urlopen('http://127.0.0.1:8000/api/health').read().decode())"`.

## Local development

```bash
cd backend && uv sync --extra dev && uv run uvicorn app.main:app --port 8000
cd frontend && npm install && npm run dev
```

Under `npm run dev`, `frontend/next.config.ts` rewrites `/api` to `http://localhost:8000`; the `BACKEND_URL` environment variable overrides that target. The production build is a static export with no rewrite, served by FastAPI.

## Tests

```bash
cd backend && uv run --extra dev pytest       # backend
cd frontend && npm test                       # frontend unit tests
cd test && npm ci                             # E2E, from here on
cd test && npx playwright install chromium   # one time
cd test && npm run e2e:up                     # build image, start test containers
cd test && npx playwright test
cd test && npm run e2e:down
```

`e2e:up` starts two throwaway containers on loopback, port 8001 with `LLM_MOCK=true` and port 8002 with no Anthropic variables, neither with a data volume. Never point BASE_URL at port 8000: the tests reset the portfolio and would wipe your data.

## Layout

```
backend/    FastAPI uv project
frontend/   Next.js static export (Tailwind, Recharts)
planning/   Plan and agent docs
test/       Playwright E2E tests and the container runner
scripts/    Podman start and stop wrappers for macOS and Windows
```

## License

MIT. See [LICENSE](LICENSE).
