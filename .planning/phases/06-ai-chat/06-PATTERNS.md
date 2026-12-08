# Phase 6: AI Chat - Pattern Map

**Mapped:** 2026-11-21
**Files analyzed:** 17 (new or modified)
**Analogs found:** 14 / 17 (3 have no codebase analog; use 06-RESEARCH.md)

Tracking note: `git ls-files` lists all of `backend/` as tracked. `frontend/` (all of it), `test/` and `db/` are UNTRACKED on disk. Frontend analogs below are untracked but exist on disk and are valid. No analog is a gitignored capability mirror.

Disk-state warning (frontend): the files on disk are the pre-Phase-5 scaffold, not the Phase 5 planned output. `frontend/app/page.tsx` still renders `<ChatPanel onActions={refresh} />` inside a 3-column grid (lines 94-114), `refresh` uses `Promise.all` (not `allSettled`), there is no `resetKey`, `frontend/lib/api.ts` `call()` throws `body.detail ?? body.error ?? HTTP n` (no `errorMessage`), and `frontend/__tests__/` has only `watchlist.test.tsx` (no `layout.test.tsx`). The planner must re-read page.tsx, api.ts and layout.test.tsx after Phase 5 executes. Backend analogs are stable.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match |
|---|---|---|---|---|
| `backend/app/config.py` (add `llm_mock()`) | config | request-response | same file `db_path()` (lines 107-109) | exact |
| `backend/app/llm/__init__.py` | config | n/a | `backend/app/services/__init__.py` | exact |
| `backend/app/llm/schema.py` | model | transform | `AddRequest` in `backend/app/routes/watchlist.py:11-14` | role-match |
| `backend/app/llm/mock.py` | utility | transform | `backend/app/services/tickers.py` (regex + normalize) | role-match |
| `backend/app/llm/client.py` | service | request-response (external API) | `backend/app/services/pricing.py` / `AppError` use in `watchlist.py` | partial |
| `backend/app/services/chat.py` | service | CRUD + orchestration | `backend/app/services/watchlist.py` + `portfolio.py` | exact |
| `backend/app/routes/chat.py` | route | request-response | `backend/app/routes/watchlist.py` | exact |
| `backend/app/main.py` (router + `chat_lock`) | config | n/a | same file lines 78-88 | exact |
| `backend/tests/conftest.py` (env-clearing fixture) | test | n/a | same file `no_massive_key` lines 8-11 | exact |
| `backend/tests/llm/test_mock_reply.py`, `test_reply_schema.py` | test | transform | `backend/tests/services/test_tickers.py` | role-match |
| `backend/tests/llm/test_llm_client.py` | test | request-response | none (httpx2.MockTransport) | no analog |
| `backend/tests/services/test_chat_service.py` | test | CRUD | `backend/tests/services/test_watchlist.py` | exact |
| `backend/tests/api/test_chat_api.py` | test | request-response | `backend/tests/api/test_watchlist_api.py` | exact |
| `frontend/components/ChatPanel.tsx` (rewrite) | component | request-response | same file (scaffold) + `Watchlist.tsx` | exact |
| `frontend/app/page.tsx` (layout, resetKey, onReply) | component | request-response | same file | exact |
| `frontend/next.config.ts` (proxyTimeout) | config | n/a | same file | exact |
| `frontend/__tests__/chat.test.tsx` (+ update layout.test.tsx) | test | event-driven | `frontend/__tests__/watchlist.test.tsx` | role-match |

## Pattern Assignments

### `backend/app/config.py` (config)
**Analog:** same file, `db_path()` lines 107-109 (env read at call time, never at import):
```python
def db_path() -> Path:
    """SQLite file location: DB_PATH env var, else <root>/db/finally.db."""
    return Path(os.environ.get("DB_PATH", ROOT / "db" / "finally.db"))
```
Add `def llm_mock() -> bool: return os.environ.get("LLM_MOCK", "").lower() == "true"`. `load_dotenv` is at import (line 100), so `.env` leaks into tests; hence the conftest fixture below.

### `backend/app/llm/schema.py` (model, transform)
**Analog:** `backend/app/routes/watchlist.py:11-14` (pydantic `BaseModel` with docstring). Copy the model skeleton from 06-RESEARCH Pattern 4 (`TradeIn`, `WatchChangeIn`, `LlmReply`; lower-casing `mode="before"` validators; no `gt=0`).

### `backend/app/llm/mock.py` (utility, transform)
**Analog:** `backend/app/services/tickers.py` (`TICKER_RE = re.compile(r"[A-Za-z.\-]{1,5}")`, line 8). Use the 06-RESEARCH Pattern 5 regex with `re.ASCII`. No codebase excerpt beyond that; the regex table is in RESEARCH.

### `backend/app/llm/client.py` (service, external request-response)
**Analog:** none for the SDK. Error style: raise `AppError(code, detail)` with codes from `STATUS` (`backend/app/errors.py:14-25`; `chat_unavailable` -> 503 already present):
```python
class AppError(Exception):
    def __init__(self, code: str, detail: str):
        super().__init__(detail)
        self.code = code
        self.detail = detail
```
Follow 06-RESEARCH Patterns 1-3 (explicit `auth_token=`/`base_url=`, three strategies, `ADVANCE` tuple, never `except Exception`, fixed detail strings, log only class and status). Import `logging` as `logger = logging.getLogger(__name__)` as in `errors.py:10`.

### `backend/app/services/chat.py` (service, CRUD + orchestration)
**Analog:** `backend/app/services/watchlist.py` and `portfolio.py`.

Imports pattern (watchlist.py:6-17):
```python
from app.config import DEFAULT_USER
from app.db import Database
from app.db.database import new_id, now
from app.errors import AppError
from app.market import MarketDataSource, PriceCache
```
Service signature convention `(db, cache, source, ...)`; shared functions to call (portfolio.py:32-39, watchlist.py:69-71):
```python
async def execute_trade(db, cache, source, ticker: str, quantity: float, side: str) -> dict
async def add_ticker(db, cache, source, raw: str) -> dict
async def remove_ticker(db, cache, source, raw: str) -> dict   # cache arg IS required
def get_portfolio(db, cache) -> dict
def list_watchlist(db, cache) -> list[dict]
```
Write pattern (watchlist.py add_ticker, 63-72): `async with db.write() as conn: conn.execute("INSERT ... VALUES (?, ?, ...)", (new_id(), DEFAULT_USER, ..., now()))`. Rule from module docstring: inside a `db.write()` block read via `conn` and await nothing. Reads outside use `db.query(sql, params)` / `db.query_one(...)` (sqlite3.Row). History query: `ORDER BY created_at DESC, rowid DESC LIMIT 20`, reversed. Per-action capture: `except AppError as exc` only, record `exc.detail`. One `db.write()` block inserting user row (actions NULL) and assistant row (actions JSON). Table columns: `backend/app/db/schema.sql:38-45`.

### `backend/app/routes/chat.py` (route, request-response)
**Analog:** `backend/app/routes/watchlist.py` (full file, 35 lines):
```python
router = APIRouter(prefix="/api/watchlist")

class AddRequest(BaseModel):
    ticker: str

@router.post("")
async def post_watchlist(body: AddRequest, request: Request) -> dict:
    state = request.app.state
    return await add_ticker(state.db, state.cache, state.source, body.ticker)
```
Copy: `APIRouter(prefix="/api/chat")`, body model with `Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]`, `state = request.app.state`, sync `def` GET for DB-only reads, `async def` POST holding `state.chat_lock`. Errors are rendered by the registered handlers (`errors.py`), so routes have no try/except. Blank/too-long body -> existing `validation_handler` -> 400 `invalid_request`.

### `backend/app/main.py` (config)
**Analog:** same file. Router registration at lines 47 and 84-87:
```python
from app.routes import health, portfolio, watchlist
...
app.include_router(watchlist.router)
```
Add `chat` to the import and `app.include_router(chat.router)`; set `app.state.chat_lock = asyncio.Lock()` next to `app.state.cache = PriceCache()` in `create_app()` (line 81; `asyncio` already imported).

### `backend/tests/conftest.py` (test fixture)
**Analog:** same file lines 8-11:
```python
@pytest.fixture(autouse=True)
def no_massive_key(monkeypatch):
    monkeypatch.delenv("MASSIVE_API_KEY", raising=False)
```
Add a sibling autouse fixture looping `monkeypatch.delenv(name, raising=False)` over `ANTHROPIC_AUTH_TOKEN, ANTHROPIC_API_KEY, ANTHROPIC_BASE_URL, ANTHROPIC_MODEL, LLM_MOCK`. `FrozenSource`/`make_source` (lines 14-46) price any added ticker at 100.0.

### `backend/tests/services/test_chat_service.py` (test, CRUD)
**Analog:** `backend/tests/services/test_watchlist.py`. Fixtures from `backend/tests/services/conftest.py` (`db`, `cache`, `source`); async tests need no marker (asyncio_mode auto):
```python
@pytest.fixture
async def started(source):
    await source.start(DEFAULT_TICKERS)
    return source

async def test_list_order_is_seed_order(db, cache):
    assert tickers(db, cache) == DEFAULT_TICKERS
```
Use `pytest.raises(AppError)` style and `AsyncMock` for `ask` (imports at test_watchlist.py:3-11). Unique basename required (no `__init__.py` in test subdirs).

### `backend/tests/api/test_chat_api.py` (test, request-response)
**Analog:** `backend/tests/api/test_watchlist_api.py` with `frozen_client` from `backend/tests/api/conftest.py:190-201` (real app, AAPL at 100.0, snapshot interval disabled; a plain `client` fixture at 183-187 exists). Pattern:
```python
def test_post_adds_ticker_then_get_lists_it(frozen_client):
    response = frozen_client.post("/api/watchlist", json={"ticker": "PYPL"})
    assert response.status_code == 200
```
Set `monkeypatch.setenv("LLM_MOCK", "true")` before the client fixture builds the app (or inside via fixture ordering). Missing-token test: leave env cleared, assert 503 and `"ANTHROPIC_AUTH_TOKEN" in detail`, then `GET /api/health` and trades still 200.

### `backend/tests/llm/test_llm_client.py`
No analog. Use 06-RESEARCH "SDK tests with no network" `gateway()` helper (lines 446-475). `tests/llm/` contains only a stale `__pycache__` and no sources.

### `frontend/components/ChatPanel.tsx` (component) - UNTRACKED
**Analog:** the existing scaffold, same file. Keep these (lines 7-37, 83-93, 109-118): `ActionLines` text format `{l.ok ? "Executed" : "Failed"}: {l.text}{l.error ? ` (${l.error})` : ""}`, test ids `chat-action`, `chat-loading`, `chat-error`, `` `chat-${m.role}` ``, `chat-log`, input `aria-label="chat message"`, placeholder `Ask FinAlly...`, `Send` button. Fix per UI-SPEC: action keys use index (scaffold uses `t-${ticker}-${side}-${quantity}`, line 11, which collides); history catch (line 47 `.catch(() => {})`) must show an error row with Retry; add `aside data-testid="chat-panel"`, collapse toggle, `aria-live`, read-only input while pending, `resetKey` reload, rename prop `onActions` -> `onReply` (UI-SPEC line 263). Core send flow to keep (lines 53-72): trim, guard `!text || loading`, `api.chat(text)`, callback on success only, `setError((e as Error).message)` on failure, `finally setLoading(false)`. UI-SPEC says do not add a local user message before reply and keep typed text on error, so the optimistic append at line 58 and `setInput("")` at line 56 change.

Styling analog for Panel title bar: `Watchlist.tsx` / `Panel.tsx` (read before writing).

### `frontend/app/page.tsx` (component) - UNTRACKED
**Analog:** same file; wiring today is `<ChatPanel onActions={refresh} />` (line 112) inside `<main className="grid ... grid-cols-[...]">` (line 94). Phase 6 target (UI-SPEC line 263): `<ChatPanel resetKey={resetKey} onReply={refresh} />` as last child of `main`, `resetKey` incremented inside `reset()` (lines 78-83 today: `await api.reset(); setSelected("AAPL"); await refresh();`). Re-anchor to the Phase 5 executed file first.

### `frontend/next.config.ts` (config) - UNTRACKED
**Analog:** same file lines 7-12: dev branch is a ternary spreading `rewrites`. Add `experimental: { proxyTimeout: 180000 }` in the `dev` branch only.

### `frontend/__tests__/chat.test.tsx` (test) - UNTRACKED
**Analog:** `frontend/__tests__/watchlist.test.tsx`:
```tsx
import { act, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
beforeEach(() => vi.useFakeTimers());
afterEach(() => vi.useRealTimers());
```
Flat `test(...)` style, `@/` alias imports, `render`/`rerender`/`screen`. Add `vi.mock("@/lib/api")` for `chatHistory`/`chat`. No `layout.test.tsx` exists on disk; if Phase 5 adds it, extend its Panel-title list or keep the chat outside the scanned grid.

## Shared Patterns

### Error contract
**Source:** `backend/app/errors.py:14-25, 41-44`. Raise `AppError("<code>", detail)`; handlers render `{"error", "detail"}` with `STATUS[code]`. Chat uses `chat_unavailable` (503) with fixed detail strings, never `str(exc)` from SDK errors.
**Apply to:** `llm/client.py`, `services/chat.py`, `routes/chat.py`.

### Service call shape and writes
**Source:** `backend/app/services/watchlist.py:6-17,63-72`, `portfolio.py:32-56`. Services take `(db, cache, source, ...)`; routes read `request.app.state`; all writes in `async with db.write() as conn`; ids via `new_id()`, timestamps via `now()`, user via `DEFAULT_USER`.

### Frontend API errors
**Source:** `frontend/lib/api.ts:4-13` (`call()` throws `Error(body.detail ?? ...)`). A 503 `detail` therefore surfaces verbatim in the panel (UI-14). Keep `api.chatHistory` and `api.chat` names (lines 29-31).

## No Analog Found

| File | Role | Data Flow | Reason |
|---|---|---|---|
| `backend/app/llm/client.py` (SDK parts) | service | external API | No SDK or external HTTP-API client exists yet; use RESEARCH Patterns 1-3 |
| `backend/tests/llm/test_llm_client.py` | test | request-response | No MockTransport tests exist; use RESEARCH gateway() helper |
| `backend/app/llm/mock.py` regex details | utility | transform | Only `TICKER_RE` exists; use RESEARCH Pattern 5 |

## Metadata

**Analog search scope:** `backend/app`, `backend/tests`, `frontend/{app,components,lib,__tests__}`, `frontend/next.config.ts`
**Files scanned:** ~25
**Pattern extraction date:** 2026-11-21
