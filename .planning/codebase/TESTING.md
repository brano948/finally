---
last_mapped_commit: 0244411a3df483378df7fed41f443c7424d5da18
last_mapped_at: 2026-11-18
---
# Testing Patterns

**Analysis Date:** 2026-11-18

## Test Framework

**Runner:**
- pytest >=8.3 with pytest-asyncio >=0.24 (`asyncio_mode = "auto"`, function-scoped loop)
- Config: `[tool.pytest.ini_options]` in `backend/pyproject.toml` (`testpaths = ["tests"]`, `test_*.py`, `Test*`, `test_*`)

**Assertion Library:**
- Plain `assert`; `pytest.raises` for exceptions

**Run Commands:**
```bash
cd backend
uv run --extra dev pytest -v              # Run all tests
uv run --extra dev pytest tests/market/test_cache.py -v   # One file
uv run --extra dev pytest --cov=app       # Coverage
```

## Test File Organization

**Location:**
- Separate tree mirroring `app/`: `backend/tests/market/` for `backend/app/market/`. New subsystems get `backend/tests/<subsystem>/` with an `__init__.py` (stale `__pycache__` shows planned `tests/api/`, `tests/db/`, `tests/llm/`)

**Naming:**
- `test_<module>.py` (`test_cache.py`, `test_stream.py`); `test_contract.py` for interface conformance

**Structure:**
```
backend/tests/
├── conftest.py            # shared fixtures (event loop policy)
└── market/
    ├── test_cache.py
    ├── test_contract.py   # parametrized over sim + massive
    ├── test_factory.py
    ├── test_massive.py
    ├── test_models.py
    ├── test_simulator.py
    ├── test_simulator_source.py
    └── test_stream.py
```

## Test Structure

**Suite Organization:**
```python
"""Tests for the Massive data source.

Snapshots are built with the real ``TickerSnapshot.from_dict`` (not MagicMock),
so a wrong attribute name fails the test.
"""

# --- parse_snapshot (pure function) ---

class TestParseSnapshot:
    def test_full_sample_from_docs(self):
        q = parse_snapshot(s)
        assert isinstance(q, Quote)
```
- Module docstring explains the test strategy
- Group by unit with `class Test<Thing>:` and `# --- section ---` comments; top-level async functions are also fine (`test_contract.py`)
- Test names describe behavior: `test_unchanged_price_does_not_reset_change_clock`

**Patterns:**
- Setup via small module-level builder helpers (`snap(...)`, `make_source(...)` in `backend/tests/market/test_massive.py`)
- Teardown in yield fixtures (`yield src, cache; await src.stop()`)
- Async tests are plain `async def test_...` (auto mode, no marker needed)

## Mocking

**Framework:** pytest `monkeypatch`, `unittest.mock.patch.dict` for env vars

**Patterns:**
```python
# Patch only the network method on the real client instance
monkeypatch.setattr(src._client, "get_snapshot_all",
                    lambda **kw: [snap(t, 100.0, 99.0) for t in kw["tickers"]])

# Freeze time
now = [1000.0]
monkeypatch.setattr("app.market.cache.time.time", lambda: now[0])

# Environment
with patch.dict(os.environ, {"MASSIVE_API_KEY": "test-key"}, clear=True):
    source = create_market_data_source(cache)
```
- Hand-written fakes over MagicMock: `FakeRequest` in `backend/tests/market/test_stream.py` simulates disconnect after N checks

**What to Mock:**
- Network calls (Massive REST client methods), wall clock, env vars, the HTTP request object

**What NOT to Mock:**
- Domain objects (`PriceCache`, `PriceUpdate`) and library models (`TickerSnapshot.from_dict`) - use real ones so wrong attributes fail

## Fixtures and Factories

**Test Data:**
```python
@pytest.fixture(params=["sim", "massive"])
async def source(request, monkeypatch):
    cache = PriceCache()
    if request.param == "sim":
        src = SimulatorDataSource(cache, update_interval=0.01)
    else:
        src = MassiveDataSource("k", cache, poll_interval=0.01)
        ...
    yield src, cache
    await src.stop()
```
- Shrink intervals (`0.01`) instead of sleeping for real periods

**Location:**
- Shared: `backend/tests/conftest.py`; module-specific helpers live at the top of the test file

## Coverage

**Requirements:** None enforced. `[tool.coverage]` in `backend/pyproject.toml`: source `app`, omits `tests/*`, excludes `__repr__`, `NotImplementedError`, `TYPE_CHECKING`, `__main__`

**View Coverage:**
```bash
uv run --extra dev pytest --cov=app --cov-report=term-missing
```

## Test Types

**Unit Tests:**
- Pure functions (GBM math, `parse_snapshot`, `build_payload`) and classes in isolation

**Integration Tests:**
- Contract tests run every `MarketDataSource` implementation through the same lifecycle (`backend/tests/market/test_contract.py`)
- SSE tested by calling `generate_events` directly, no HTTP server. For future routes use FastAPI `TestClient`/httpx against an app with a temp SQLite file

**E2E Tests:**
- Planned: Playwright in `test/` run from host against `test/docker-compose.test.yml` with `LLM_MOCK=true`. Not yet implemented
- Frontend unit tests (React Testing Library or similar): not yet present

## Common Patterns

**Async Testing:**
```python
async def test_prices_keep_flowing(source):
    src, cache = source
    await src.start(["AAPL"])
    v = cache.version
    await asyncio.sleep(0.05)
    assert cache.version > v
```

**Error Testing:**
```python
with pytest.raises(BadResponse):
    await source.validate_ticker("AAPL")
```
- Use `caplog` (with `logging` level) to assert log de-duplication behavior in pollers

---

*Testing analysis: 2026-11-18*
