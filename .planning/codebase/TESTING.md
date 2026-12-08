---
last_mapped_commit: 015b4f3d6409b16b23d6d51b7060e19de71a4767
last_mapped_at: 2026-11-18
---
# Testing Patterns

**Analysis Date:** 2026-11-18

## Test Framework

**Backend:**
- pytest >=8.3, pytest-asyncio (`asyncio_mode = "auto"`), pytest-cov, httpx / FastAPI `TestClient`. Config in `backend/pyproject.toml`.

**Frontend:**
- Vitest 5 + jsdom + React Testing Library + jest-dom (`frontend/vitest.config.ts`, `frontend/vitest.setup.ts`, `globals: true`).

**E2E:**
- Playwright ^1.65 (`test/playwright.config.ts`), `workers: 1`, 30s timeout, `BASE_URL` default `http://localhost:8000`.

**Run Commands:**
```bash
cd backend && uv run pytest                      # all backend tests
cd backend && uv run pytest --cov=app            # coverage
cd backend && uv run ruff check .                # lint
cd frontend && npm test                          # vitest run
cd test && npm run e2e:up                        # build image, start mock (8001) and no-key (8002) containers
cd test && npx playwright test                   # E2E against both containers
cd test && npm run e2e:down                      # remove the containers
```

## Test File Organization

**Location:** separate trees, not co-located.
- `backend/tests/market/` (cache, contract, factory, massive, models, simulator, simulator_source, stream), `backend/tests/api/` (api, chat, stream), `backend/tests/db/test_database.py`.
- `frontend/__tests__/watchlist.test.tsx`.
- `test/e2e/app.spec.ts`.

**Naming:** `test_<subject>.py`; test functions `test_<behavior>`; classes `Test<Subject>` used in market tests.

## Test Structure

Market tests group in classes with docstrings:
```python
class TestGBMSimulator:
    """Unit tests for the GBM price simulator."""

    def test_remove_ticker(self):
        """Test removing a ticker."""
        sim = GBMSimulator(tickers=["AAPL", "GOOGL"])
        sim.remove_ticker("GOOGL")
        assert "GOOGL" not in sim.step()
```
API tests are flat functions with a helper and compact assertions:
```python
def trade(client, ticker="AAPL", quantity=10, side="buy"):
    return client.post("/api/portfolio/trade", json={...})

def test_insufficient_cash(client):
    r = trade(client, quantity=1000000)
    assert r.status_code == 400 and r.json()["error"] == "insufficient_cash"
```
Frontend tests are flat `test("...", ...)` with `vi.useFakeTimers()` in `beforeEach`.

## Mocking

- Prefer the real app on a temp DB over mocks. Fixture in `backend/tests/api/conftest.py`:
```python
@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.delenv("MASSIVE_API_KEY", raising=False)
    with TestClient(create_app()) as c:
        yield c
```
- Environment control via `monkeypatch.setenv/delenv`; simulator is the default market source, LLM uses `LLM_MOCK=true` deterministic replies (`backend/app/llm/mock.py`).
- Frontend: Vitest fake timers for the price-flash class; pure helpers (`liveTotal`, `pnlFill`, `appendPoint`) tested directly.
- Mock only external services (Massive, Anthropic); do not mock the DB or price cache.

## Fixtures and Factories

- Fixtures: `client` (API), temp paths via `tmp_path`. Test data is inline literals; frontend builds data with a small factory (`price(p)` in `frontend/__tests__/watchlist.test.tsx`). `backend/tests/conftest.py` sets the default event loop policy.

## Coverage

- No threshold enforced. `[tool.coverage.*]` in `backend/pyproject.toml` sources `app`, omits `tests/*`.
- View: `cd backend && uv run pytest --cov=app --cov-report=term-missing`.

## Test Types

**Unit:** market simulator/cache/models/Massive parsing, DB init, frontend pure helpers and flash behavior.
**Integration:** API tests through `TestClient` against a real temp SQLite (trades, watchlist, reset, chat, stream route registration).
**E2E:** `test/e2e/app.spec.ts` with `data-testid` (`cash`, `status-dot`, `watch-<T>`, `pos-<T>`) and aria labels (`trade ticker`, `add ticker`). `beforeEach` resets via `request.post("/api/portfolio/reset")`, then waits for the status dot `title="connected"`. Helpers `money()` and `buy()` are local to the spec.

## Common Patterns

**Async testing:** write `async def test_...` directly (auto mode, no decorator).

**Error testing:** assert contract body, e.g. `r.json()["error"] == "invalid_ticker"` and status codes 400/404.

**Statistical/property checks:** loops over many steps (`for _ in range(10_000)` for positive GBM prices).

**Adding tests:** backend API tests go in `backend/tests/api/` using the `client` fixture; service/market unit tests in `backend/tests/market/`; new UI tests in `frontend/__tests__/`; user-flow scenarios in `test/e2e/app.spec.ts`.

---

*Testing analysis: 2026-11-18*
