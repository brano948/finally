---
last_mapped_commit: 0244411a3df483378df7fed41f443c7424d5da18
last_mapped_at: 2026-11-18
---
# Coding Conventions

**Analysis Date:** 2026-11-18

Scope: only the backend market data subsystem exists (`backend/app/market/`). `frontend/` is empty; `test/` holds only `node_modules/` and `test-results/`. Follow these conventions for all new backend code; frontend conventions are not yet established (PLAN.md prescribes Next.js + TypeScript + Tailwind + Recharts).

## Naming Patterns

**Files:**
- snake_case modules, one concern per module: `backend/app/market/cache.py`, `massive_client.py`, `seed_prices.py`, `stream.py`
- Subsystems are packages under `backend/app/` (e.g. `app/market/`; planned `app/services/tracking.py`)

**Functions:**
- snake_case; factories are named `create_*`: `create_market_data_source` (`backend/app/market/factory.py`), `create_stream_router` (`backend/app/market/stream.py`)
- Pure helpers are module-level functions: `parse_snapshot`, `build_payload`, `is_market_closed`, `generate_events`
- Private attributes/methods prefixed with `_`: `self._prices`, `self._lock`, `self._client`

**Variables:**
- snake_case; module constants UPPER_SNAKE with units in the name: `STALE_AFTER_SECONDS`, `RETRY_MS`, `KEEPALIVE_SECONDS` (`backend/app/market/stream.py`)

**Types:**
- PascalCase classes: `PriceCache`, `PriceUpdate`, `MarketDataSource`, `SimulatorDataSource`, `MassiveDataSource`
- Concrete data sources end in `DataSource` and subclass the ABC in `backend/app/market/interface.py`
- Modern type hints everywhere: `dict[str, PriceUpdate]`, `float | None`, `collections.abc.AsyncGenerator`; use `from __future__ import annotations`

## Code Style

**Formatting:**
- Ruff, `line-length = 100`, `target-version = "py312"` (`backend/pyproject.toml`)
- E501 ignored; keep lines near 100 anyway

**Linting:**
- Ruff rules `E, F, I, N, W` (pycodestyle, pyflakes, isort, pep8-naming)
- Run: `uv run --extra dev ruff check app/ tests/`

## Import Organization

**Order (enforced by ruff `I`):**
1. `from __future__ import annotations`
2. Standard library (`asyncio`, `json`, `logging`, `time`, `threading`)
3. Third-party (`fastapi`, `numpy`, `massive`)
4. Local relative imports inside a package: `from .cache import PriceCache`

**Path Aliases:**
- None. Tests import absolute: `from app.market.cache import PriceCache`. Other subsystems import via the package public API: `from app.market import PriceCache, create_market_data_source`

## Error Handling

**Patterns:**
- Catch narrowly, only where recovery is meaningful. Example `backend/app/market/massive_client.py:155`: catch `BadResponse`, return `False` for not-found, otherwise re-`raise`
- Background loops catch broadly and log, never crash the loop: `except Exception: logger.exception("Simulator step failed")` (`backend/app/market/simulator.py:282`)
- `asyncio.CancelledError` is swallowed in `stop()` after cancelling the task (`simulator.py:245`, `massive_client.py:120`)
- Bad config falls back with a warning: invalid `MASSIVE_POLL_INTERVAL` -> `logger.warning(...)` (`backend/app/market/factory.py:26`)
- API error contract (PLAN.md section 8): body `{"error": "<code>", "detail": "..."}`; 400 validation, 404 `unknown_ticker`; Massive upstream errors map to 502/503
- No defensive programming (user CLAUDE.md): do not wrap code in try/except without a concrete recovery

## Logging

**Framework:** stdlib `logging`, `logger = logging.getLogger(__name__)` per module

**Patterns:**
- `%`-style lazy args: `logger.info("Simulator started with %d tickers", n)`
- `info` for lifecycle (start/stop, source chosen), `debug` for per-tick/poll detail, `warning` for recoverable data issues, `error`/`exception` for failures
- Repeated failures are de-duplicated (first logged at error, subsequent at debug; `massive_client.py:210-220`)
- No `print`, no emojis

## Comments

**When to Comment:**
- Sparingly; explain non-obvious reasons only (e.g. `# PriceCache defines __len__, so an empty cache is falsy: test against None.`)

**Docstrings:**
- Every module starts with a one-line docstring (`"""Thread-safe in-memory price cache."""`)
- Classes and public functions get concise docstrings describing behavior/contract, including readers/writers and edge semantics (see `PriceCache.update` in `backend/app/market/cache.py`)

## Function Design

**Size:** Short functions; modules under ~300 lines (largest: `simulator.py` 284)

**Parameters:** Dependencies injected via constructor/factory args (`MassiveDataSource(api_key, price_cache, poll_interval)`), with tunable intervals as keyword defaults so tests can shrink them

**Return Values:** Return the produced value (`PriceCache.update` returns the `PriceUpdate`); `None` for "not found" (`get`, `get_price`); immutable dataclasses with `to_dict()` for JSON (`backend/app/market/models.py`)

## Module Design

**Exports:** Package `__init__.py` re-exports the public API with an explicit `__all__` and a docstring listing it (`backend/app/market/__init__.py`)

**Barrel Files:** One per package; consumers import from the package, not submodules

**No module-level state:** routers are built by factory functions (`create_stream_router`) so tests can create them repeatedly

---

*Convention analysis: 2026-11-18*
