# FinAlly Backend

FastAPI backend for the FinAlly AI Trading Workstation.

## Structure

- `app/` - Application code
  - `main.py` - FastAPI app factory and lifespan (cache and source creation, database init, market source start and stop)
  - `config.py` - Settings read from .env (DB_PATH, DEFAULT_USER, DEFAULT_TICKERS, STARTING_CASH)
  - `db/` - SQLite connection with its write lock (`database.py`) and the schema (`schema.sql`)
  - `routes/health.py` - GET /api/health
  - `services/tracking.py` - Tickers the price source tracks, the watchlist plus positions
  - `market/` - Market data subsystem
    - `models.py` - PriceUpdate dataclass (price, previous price, baseline, daily change %)
    - `cache.py` - Thread-safe price cache
    - `interface.py` - MarketDataSource abstract interface
    - `simulator.py` - GBM-based market simulator
    - `massive_client.py` - Massive/Polygon.io API client and snapshot parser
    - `factory.py` - Data source factory
    - `stream.py` - SSE streaming endpoint
    - `seed_prices.py` - Default ticker prices and parameters

- `tests/` - Unit and integration tests
  - `api/` - Health route, startup, Massive key logging and the failure path (`pytest tests/api`)
  - `db/` - Tables, seeding, constraints and the write lock (`pytest tests/db`)
  - `market/` - Market data tests (models, cache, simulator, Massive, factory, SSE, contract tests over both sources)

## Running the Server

```bash
uv run uvicorn app.main:app --port 8000 --timeout-graceful-shutdown 2
```

Health check: http://localhost:8000/api/health

Run a single worker only, because the price cache lives in memory.

`GET /api/stream/prices` is the server-sent price stream; it sends one batched event whenever prices change, about every 500 ms on the simulator. Start uvicorn with `--timeout-graceful-shutdown 2`, because an open stream client otherwise blocks shutdown. On Windows, where port 8000 can be held by another process, run the app on port 8001 instead.

## Running Tests

The backend requires Python 3.12, which `backend/.python-version` pins; uv downloads it when it is missing.

```bash
# Install dependencies (dev tools are an optional extra, not a dependency group)
uv sync --extra dev

# Run all tests
uv run --extra dev pytest

# Run with coverage
uv run --extra dev pytest --cov=app --cov-report=html

# Run specific test file
uv run --extra dev pytest tests/market/test_simulator.py
```

## Environment Variables

- `MASSIVE_API_KEY` - Optional. If set, use real market data from Massive API. If not set, use the built-in simulator.
- `DB_PATH` - Optional. SQLite file path, default `db/finally.db` at the repository root. The parent folder is created when missing.
- `MASSIVE_POLL_INTERVAL` - Optional. Massive poll interval in seconds (default 15, minimum 2). Lower it only on paid tiers.

## Development

```bash
uv sync --extra dev
uv run --extra dev ruff check app/ tests/
uv run --extra dev ruff format app/ tests/
```
