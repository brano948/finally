# Phase 6: AI Chat - Research

**Researched:** 2026-11-21
**Domain:** LLM chat with auto-executed actions: Anthropic Python SDK structured output, a FastAPI chat service on the existing trade and watchlist services, and a React chat panel on the Phase 5 page
**Confidence:** HIGH for the SDK API and backend integration (probed against the installed SDK and the real code). MEDIUM for gateway behaviour (never observed; no valid token). MEDIUM for frontend anchoring (Phase 5 is planned but not executed).

<user_constraints>
## User Constraints (from CONTEXT.md)

No CONTEXT.md exists for this phase (discuss-phase was not run). The binding constraints come from PLAN.md sections 7 to 10, REQUIREMENTS.md, ROADMAP.md Phase 6, STATE.md and the project's CLAUDE.md files:

### Locked Decisions (from PLAN.md, REQUIREMENTS.md, ROADMAP.md)
- The official Anthropic Python SDK (`anthropic`), configured only from `.env`: `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_BASE_URL`, and `ANTHROPIC_MODEL` passed as `model`. Nothing is hardcoded (LLM-01).
- The fallback order is native SDK structured output, then a forced tool call, then JSON parsed from text with one retry. The chain stops at the first valid reply and logs which strategy won (LLM-02).
- 401 or 403 returns 503 `chat_unavailable` immediately, with no further strategies (LLM-03).
- A missing token with `LLM_MOCK` not `true`: the app starts, `POST /api/chat` returns 503 `chat_unavailable` with a detail naming the token, and trading and the watchlist keep working (LLM-04, UI-14).
- Reply schema: `message` is required; `trades` and `watchlist_changes` are optional and default to empty. A reply still malformed after the retry returns 503 and executes nothing (LLM-05).
- No token streaming: one complete JSON response and a loading indicator.
- Trades fill at the server cache price. Each action runs on its own through the shared service functions and is reported `executed` or `failed` with its error text (CHAT-04, CHAT-05).
- Context sent to the LLM: cash, positions with P&L, the watchlist with live prices, total value, the last 20 messages, and the new message (CHAT-03).
- Storage: the user message with `actions` null, and the assistant message with the actions JSON (CHAT-06).
- Mock rules (CHAT-07): case-insensitive; "buy" wins and buys 1 AAPL; otherwise the whole word "add" plus a ticker-shaped token adds that token uppercased; anything else gets a fixed reply.
- Build order: mock mode first, then the real gateway. The first real-gateway increment must also prove native structured output (STATE.md, PLAN.md section 9).
- Chat panel: a docked, collapsible sidebar with input, scrolling history from `GET /api/chat`, a loading indicator, and inline executed and failed confirmations (UI-13).

### Claude's Discretion
- Module layout, the exact fallback classification for non-auth errors, timeouts and retries, prompt wording, what is stored on a 503, concurrency control, the mock fixed-reply text, and frontend component structure (visual design is in the separate UI-SPEC).

### Deferred Ideas (OUT OF SCOPE)
- Token-by-token streaming, multi-user, confirmation dialogs, and CHAT-08 (done in Phase 3).
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| UI-13 | Docked, collapsible chat sidebar; history loaded on mount; loading indicator; inline executed and failed confirmations | Frontend section: ChatPanel reuse audit, page wiring on the Phase 5 output, the dev proxy timeout, and the test set |
| UI-14 | Missing token: the panel shows an error naming the token; the rest of the app works | The backend detail names `ANTHROPIC_AUTH_TOKEN`. The Phase 5 `errorMessage` returns `detail` verbatim for 503 |
| CHAT-01 | `POST /api/chat` returns `{message, actions}` | Chat service flow; route skeleton |
| CHAT-02 | `GET /api/chat` returns history oldest first | Ordering by `created_at, rowid` (timestamp-tie pitfall) |
| CHAT-03 | Portfolio context plus the last 20 messages | `get_portfolio` and `list_watchlist` reuse; role-ordering notes |
| CHAT-04 | Trades auto-execute at the cache price, each attempted alone | `execute_trade` reuse; per-action `AppError` capture; a loose quantity schema |
| CHAT-05 | Duplicate add or missing remove reported failed | `add_ticker` and `remove_ticker` raise `duplicate_watchlist` and `not_in_watchlist` |
| CHAT-06 | Store the user (null actions) and assistant (actions JSON) messages | `store()` in one `db.write()` block after the actions |
| CHAT-07 | Deterministic mock rules | Verified regex and an edge-case table |
| LLM-01 | SDK configured from `.env`; model from env | Constructor probe: explicit `auth_token=` and `base_url=` |
| LLM-02 | Three-strategy chain; winner logged | Strategy design, classification table, worst-case call count |
| LLM-03 | 401 and 403 stop immediately with 503 | `AuthenticationError` and `PermissionDeniedError` classes verified |
| LLM-04 | Missing token: app starts; 503 names the token | Our own env check before constructing the client (the SDK raises `TypeError`, not an API error) |
| LLM-05 | Lenient parser; malformed after the retry returns 503 with no trades | Pydantic model design; native `parse` raises `ValidationError` |
| TEST-04 | Tests for reply parsing (valid and malformed) and trade validation in the chat flow | Validation Architecture test map; `httpx2.MockTransport` drives the real SDK |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

- Keep it simple and incremental. Validate each increment. Do not over-engineer or program defensively. Use exception handling only where it is needed.
- Use `uv` only: `uv add anthropic`, `uv run --extra dev pytest`. Never pip or bare python3.
- Use the latest library APIs. The SDK on PyPI today is 2.12.0, and it uses `httpx2`, not `httpx`.
- Short modules and functions, clear docstrings, sparing comments. No emojis in code, logs or prints.
- Find the root cause with evidence before fixing.
- Backend conventions (from `backend/CLAUDE.md` and the code): services take `(db, cache, source, ...)`, routes read `request.app.state`, errors are `AppError(code, detail)` with codes in `STATUS`, and all writes go through `db.write()`.
- Run tests with `uv run --extra dev pytest -v` and lint with `uv run --extra dev ruff check app/ tests/`.
- PLAN.md section 9 says to check the current SDK docs for how `ANTHROPIC_AUTH_TOKEN` is read. That is done below, from the SDK source.

## Summary

The backend is ready for chat. `execute_trade`, `add_ticker` and `remove_ticker` already normalise tickers and quantities and raise `AppError` for every rule chat must report. `chat_messages` exists, reset already clears it, and `chat_unavailable` is already mapped to 503. Phase 6 adds `app/llm/` (schema, mock, client), `app/services/chat.py`, `app/routes/chat.py`, and an `llm_mock()` helper in config. Mock mode needs no SDK, so the first increment can ship without `uv add anthropic`.

The installed SDK (anthropic 2.12.0, published 2026-11-20) differs from what most training data and the earlier `prior-impl/` assume:
- It is built on `httpx2`.
- `messages.parse(output_format=PydanticModel)` sends the schema as `output_config.format`.
- Malformed text makes `parse` raise a pydantic `ValidationError`; it does not return `parsed_output=None`.
- With no credentials, the client constructs fine but the first request raises a plain `TypeError`, not an API error.
- `ANTHROPIC_API_KEY` silently beats `ANTHROPIC_AUTH_TOKEN` when both are set.
- `transform_schema` moves numeric constraints such as `gt=0` into descriptions, so the server does not enforce them, and the SDK then rejects the whole reply locally.

Each of these changes how the chain should be built.

The frontend has two catches. The Phase 5 plans remove `ChatPanel` from `page.tsx`, and they add a layout test that asserts the exact list of Panel titles. Phase 6 must re-add the panel and update that test. Also, the Next 16.4.6 dev rewrite cuts proxied requests at 30 s by default, which a slow LLM reply (up to four gateway calls) can exceed.

**Primary recommendation:** Build mock mode end to end first (backend, then the panel). Then add the real client as three small strategy functions over one injected `AsyncAnthropic`. Classify errors explicitly: auth stops, request rejections and parse failures advance, and transport failures stop. Test every branch by passing the real SDK an `httpx2.MockTransport`, with no network and no fakes of SDK internals.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Chat request validation (length, non-empty) | API / Backend | Browser (disable Send when blank) | The server is the trust boundary |
| LLM call, fallback chain, reply parsing | API / Backend | — | The token stays server-side; never in the browser |
| Mock replies | API / Backend | — | Deterministic and the same for E2E |
| Trade and watchlist execution | API / Backend (shared services) | Database | One service function each (PLAN.md section 8) |
| Chat persistence and history | Database | API / Backend | `chat_messages` table, one write block |
| Portfolio context assembly | API / Backend | — | Reuses `get_portfolio` and `list_watchlist` |
| Chat panel, loading, inline actions, error display | Browser / Client | — | Static export; React text only |
| Refresh of portfolio, watchlist and history after a reply | Browser / Client | — | The Phase 5 page `refresh()` owns these reads |
| Dev proxy timeout | Frontend dev server (Next rewrite) | — | Local dev only; the container is one origin |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `anthropic` (Python) | 2.12.0 (latest on the PyPI index this session; requires Python >=3.10) | `AsyncAnthropic`, `messages.parse`, `messages.create`, typed exceptions | Mandated by PLAN.md section 9. `[CITED: platform.claude.com/docs/en/build-with-claude/structured-outputs]` The version and behaviour come from installing it in a scratch env and probing it. The legitimacy gate says SUS (see audit) |
| `pydantic` | 2.12.5 (already in the backend env via FastAPI) | Reply schema, request validation, JSON Schema | Already used by the routes. `messages.parse` takes the model directly |
| FastAPI, pytest, pytest-asyncio, httpx, ruff | as in `backend/pyproject.toml` | Existing stack | No change |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `httpx2` | 2.16.2 (transitive dependency of anthropic, `httpx2<3,>=2.0.0`) | `httpx2.MockTransport` and `httpx2.AsyncClient` for SDK tests | Tests only. Import it as a transitive dependency; do not `uv add` it separately |
| Next.js | 16.4.6 (installed) | `experimental.proxyTimeout` for the dev rewrite | Local dev only |
| Vitest 5, @testing-library/react 16, jsdom | as installed | ChatPanel tests | Already in `frontend/package.json` |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| A real SDK with `httpx2.MockTransport` in tests | A hand-written fake client (as in prior-impl) | A fake skips the SDK's exception mapping and its `parse` validation, which is exactly the behaviour under test. Use a fake only for the service-level "LLM returns X" tests (monkeypatch `ask`) |
| `messages.parse(output_format=Model)` | `messages.create(output_config={"format": {...}})` plus manual `json.loads` | `parse` already transforms the schema and validates. Use `create` only for the tool and text strategies |
| Strict tool use (`strict: True`) | — | Not needed. The tool is the second strategy for gateways that drop `output_config`; `strict` relies on the same grammar pipeline, so it adds nothing there |

**Installation (increment 3, after the human-verify checkpoint):**
```bash
cd backend && uv add anthropic
```
Do not add `anthropic` in the mock-mode increment; nothing imports it there.

## Package Legitimacy Audit

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| anthropic | PyPI | latest release published 2026-11-20; release history back to 0.2.2 | unknown (gate reported null) | github.com/anthropics/anthropic-sdk-python | [SUS] (reasons: too-new, unknown-downloads) | Flagged: the planner adds `checkpoint:human-verify` before `uv add anthropic` |
| httpx2 | PyPI (transitive) | latest release published 2026-11-16 | unknown | github.com/pydantic/httpx2 | [SUS] (too-new, unknown-downloads) | Flagged: arrives with anthropic. Verify it in the same checkpoint (confirm the `pydantic/httpx2` org) |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** `anthropic`, `httpx2`. Both SUS verdicts come from "too-new" (a release in the last week) and missing download stats, not from missing repos. The repos are the official `anthropics` and `pydantic` orgs. No postinstall hooks apply to PyPI wheels. `[VERIFIED: gsd-tools package-legitimacy check output this session]`

## Architecture Patterns

### System Architecture Diagram

```
Browser ChatPanel ──POST /api/chat {message}──▶ routes/chat.py (pydantic: 1..2000 chars)
      ▲                                                │
      │                                       chat lock (one chat at a time)
      │                                                ▼
      │                                    services/chat.py: handle(message)
      │                                                │
      │                           ┌── LLM_MOCK=true ───┴─── else ──────────────┐
      │                           ▼                                            ▼
      │                    llm/mock.py                          env check (token, base URL, model)
      │                    mock_reply(text)                       missing ─▶ AppError 503 (names token)
      │                           │                                            ▼
      │                           │                          build context: get_portfolio + list_watchlist
      │                           │                          + last 20 chat_messages + new message
      │                           │                                            ▼
      │                           │                          llm/client.py ask():
      │                           │                            native parse ─fail(4xx/parse)─▶ forced tool
      │                           │                              ─fail─▶ JSON text (+1 retry) ─fail─▶ 503
      │                           │                            401/403 at any step ─▶ 503 at once
      │                           │                            connection/timeout/429/5xx ─▶ 503 at once
      │                           └──────────────┬─────────────────────────────┘
      │                                          ▼ LlmReply (validated)
      │                    run_actions: for each trade ─▶ execute_trade(...)   (AppError ─▶ failed)
      │                                 for each change ─▶ add_ticker / remove_ticker (AppError ─▶ failed)
      │                                          ▼
      │                    store(): one db.write() ─▶ user row (actions NULL) + assistant row (actions JSON)
      │                                          ▼
      └──────────── 200 {message, actions} ◀─────┘   then the page calls refresh() (watchlist, portfolio, history)
```

### Recommended Project Structure
```
backend/app/
├── config.py            # + llm_mock() helper (env read at call time)
├── llm/
│   ├── __init__.py
│   ├── schema.py        # LlmReply, TradeIn, WatchChangeIn (pydantic)
│   ├── mock.py          # mock_reply(text) -> LlmReply
│   └── client.py        # check_configured(), ask(system, messages, client=None), 3 strategies
├── services/chat.py     # build_context, get_history, run_actions, store, handle
├── routes/chat.py       # POST/GET /api/chat
└── main.py              # include chat router; app.state.chat_lock = asyncio.Lock()
backend/tests/
├── llm/test_reply_schema.py   # parsing valid and malformed shapes (TEST-04)
├── llm/test_mock_reply.py     # CHAT-07 table
├── llm/test_llm_client.py     # chain branches via httpx2.MockTransport (LLM-02/03/05)
├── services/test_chat_service.py  # per-action failures, storage, 503 executes nothing
└── api/test_chat_api.py       # HTTP contract, missing token, GET history order
frontend/
├── components/ChatPanel.tsx   # rewritten from the scaffold
├── app/page.tsx               # re-adds ChatPanel next to the Phase 5 grid; onActions=refresh
├── next.config.ts             # + experimental.proxyTimeout in the dev branch
└── __tests__/chat.test.tsx
```
Test file basenames must be unique across `tests/`. The test subdirectories have no `__init__.py`, so pytest's default import mode clashes on duplicate basenames. The existing suite avoids this on purpose (`test_watchlist.py` in services, `test_watchlist_api.py` in api). Note that `backend/tests/llm/` holds only stale `__pycache__` files (`test_chat`, `test_client`, `test_mock`) from an earlier attempt and no sources. `[VERIFIED: ls backend/tests/llm this session]`

### Pattern 1: Explicit client construction from env
**What:** Check the env yourself, then pass `auth_token=` and `base_url=` explicitly.
**Why:** In SDK 2.12.0, explicit constructor credentials switch off env credential lookup. Otherwise `ANTHROPIC_API_KEY` (for example, in the developer's shell) wins over `ANTHROPIC_AUTH_TOKEN`, with only a log warning. `[VERIFIED: anthropic 2.12.0 AsyncAnthropic.__init__ docstring: "If both ANTHROPIC_API_KEY and ANTHROPIC_AUTH_TOKEN are set, the API key is used"; static_credential_from_env returns (api_key, None) when api_key is set]`

Both `auth_token` and `api_key` produce the header `Authorization: Bearer <value>`, and no `X-Api-Key` header is sent. `[VERIFIED: MockTransport probe: "auth header: Bearer tok-secret | x-api-key: None", and the same for api_key]` With no credentials, the client constructs (`base_url` defaults to `https://api.anthropic.com`), and the first request raises `TypeError("Could not resolve authentication method...")` before any network call. `[VERIFIED: probe2 output]` So LLM-04 must be an explicit env check, not an SDK exception handler.

```python
# Source: probed against anthropic 2.12.0 (constructor signature and env behaviour)
import os
from anthropic import AsyncAnthropic

REQUIRED = ("ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL", "ANTHROPIC_MODEL")

def check_configured() -> None:
    """Raise chat_unavailable naming every missing ANTHROPIC_* variable."""
    missing = [name for name in REQUIRED if not os.environ.get(name)]
    if missing:
        raise AppError("chat_unavailable", f"AI chat is not configured: missing {', '.join(missing)}")

def make_client() -> AsyncAnthropic:
    """One client per request, credentials passed explicitly from env."""
    return AsyncAnthropic(
        auth_token=os.environ["ANTHROPIC_AUTH_TOKEN"],
        base_url=os.environ["ANTHROPIC_BASE_URL"],
        timeout=TIMEOUT_SECONDS,   # [ASSUMED] 30.0
        max_retries=1,             # [ASSUMED] SDK default is 2
    )
```
The env names come from `.env.example` lines 1-4 `[VERIFIED: .env.example:1-4]`: `ANTHROPIC_AUTH_TOKEN=your-token-here`, `ANTHROPIC_BASE_URL=https://your-anthropic-compatible-endpoint`, `ANTHROPIC_MODEL=your-model-name`. The `chat_unavailable` code is in `STATUS` `[VERIFIED: backend/app/errors.py:22]`: `"chat_unavailable": 503,`.

SDK defaults: `timeout = Timeout(connect=5.0, read=600, write=600, pool=600)` and `max_retries = 2`. The SDK auto-retries 408, 409, 429, >=500 and connection errors, and never retries other 4xx. `[VERIFIED: anthropic/_constants.py DEFAULT_TIMEOUT, DEFAULT_MAX_RETRIES; _base_client._should_retry]` A 10-minute read timeout is far too long behind a 30 s dev proxy, so set an explicit timeout. Using `AsyncAnthropic` (not the sync `Anthropic`) inside the async FastAPI handler avoids blocking the event loop that also runs the SSE stream and the snapshot task. `[ASSUMED: standard asyncio reasoning]` The client is an async context manager (`__aenter__` exists), so use `async with make_client() as client:` to close the connection pool after each request. `[VERIFIED: probe4]`

### Pattern 2: The three strategies over one client
```python
# Source: anthropic 2.12.0 AsyncMessages.parse / create signatures (read this session)
async def native(client, model, system, messages) -> LlmReply:
    """SDK structured output: schema sent as output_config.format; SDK validates."""
    response = await client.messages.parse(
        model=model, max_tokens=MAX_TOKENS, system=system, messages=messages,
        output_format=LlmReply,
    )
    if response.parsed_output is None:      # no text block at all
        raise ValueError("no structured output in reply")
    return response.parsed_output           # malformed text already raised ValidationError

async def forced_tool(client, model, system, messages) -> LlmReply:
    """Force one tool call whose input_schema is the reply schema."""
    response = await client.messages.create(
        model=model, max_tokens=MAX_TOKENS, system=system, messages=messages,
        tools=[{"name": TOOL, "description": "Send the reply to the user",
                "input_schema": LlmReply.model_json_schema()}],
        tool_choice={"type": "tool", "name": TOOL},
    )
    block = next((b for b in response.content if b.type == "tool_use"), None)
    if block is None:
        raise ValueError("no tool_use block in reply")
    return LlmReply.model_validate(block.input)

async def json_text(client, model, system, messages) -> LlmReply:
    """Ask for bare JSON; on a parse failure retry once with the error, then give up."""
    ...  # attempt 1 -> on ValidationError/ValueError append assistant text + user correction -> attempt 2
```
Verified facts behind this sketch:
- `messages.parse(..., output_format=...)` exists on `AsyncMessages`, and the SDK merges it into `output_config={"format": {"type": "json_schema", "schema": ...}}`. A mapping passed as `output_format` raises `TypeError`. `[VERIFIED: anthropic/resources/messages/messages.py:3255-3360]`
- On malformed text, `parse` raises `pydantic_core.ValidationError` (a subclass of `ValueError`). `[VERIFIED: probe "malformed parse raises: pydantic_core._pydantic_core ValidationError"; issubclass(ValidationError, ValueError) is True]`
- `parsed_output` is a property that returns the first text block's parsed value, or None. `[VERIFIED: anthropic/types/parsed_message.py:78-81]`
- The forced tool call returns a `tool_use` block whose `.input` is a dict. `[VERIFIED: probe "tool block: tool_use {'message': 'ok'}"]`
- `tool_choice={"type": "tool", "name": ...}`. `[VERIFIED: anthropic/types/tool_choice_tool_param.py:14]`
- Never use `next(...)` without a default inside a coroutine. A `StopIteration` becomes `RuntimeError: coroutine raised StopIteration`. `[VERIFIED: probe this session]` prior-impl `forced_tool` has exactly this bug.

### Pattern 3: Explicit error classification (the chain loop)

| Failure | SDK type (2.12.0) | Action | Why |
|---|---|---|---|
| 401 | `anthropic.AuthenticationError` (status 401) | Stop. 503 `chat_unavailable`, detail "AI gateway rejected the token (401)" | LLM-03 |
| 403 | `anthropic.PermissionDeniedError` (status 403) | Stop. 503 as above (403) | LLM-03 |
| 400, 404, 422 (unsupported `output_config` or tools, or a schema rejected) | `BadRequestError`, `NotFoundError`, `UnprocessableEntityError` | Advance to the next strategy | The request shape is strategy-specific |
| Reply does not validate, or has no text or tool block | `pydantic.ValidationError`, `ValueError` | Advance (json_text: retry once, then fail) | LLM-05 |
| 429, 408, 409, 5xx, 529 | `RateLimitError`, `InternalServerError`, `OverloadedError`, and others (SDK already retried) | Stop. 503 "AI service unavailable, try again" | Not strategy-specific. Another strategy would only multiply calls |
| Connection error or timeout | `APIConnectionError`, `APITimeoutError` | Stop. 503 as above | Same reason |

All the status classes subclass `APIStatusError` and carry `.status_code`. `[VERIFIED: anthropic/_exceptions.py:85-259 and probe output "400 BadRequestError ... 401 AuthenticationError ... 403 PermissionDeniedError ... 404 NotFoundError ... 500 InternalServerError ... 529 OverloadedError"; connect error -> APIConnectionError]`

```python
# Recommended shape (exception names verified; messages and constants [ASSUMED])
ADVANCE = (anthropic.BadRequestError, anthropic.NotFoundError,
           anthropic.UnprocessableEntityError, ValueError)  # ValidationError is a ValueError
STRATEGIES = (native, forced_tool, json_text)

async def ask(system, messages, client) -> LlmReply:
    model = os.environ["ANTHROPIC_MODEL"]
    for strategy in STRATEGIES:
        try:
            reply = await strategy(client, model, system, messages)
        except (anthropic.AuthenticationError, anthropic.PermissionDeniedError) as exc:
            logger.warning("LLM auth failed: status %s", exc.status_code)
            raise AppError("chat_unavailable", f"AI gateway rejected the token ({exc.status_code})") from None
        except ADVANCE as exc:
            logger.info("LLM strategy %s failed: %s", strategy.__name__, type(exc).__name__)
            continue
        except anthropic.APIError as exc:
            logger.warning("LLM gateway error: %s", type(exc).__name__)
            raise AppError("chat_unavailable", "AI service unavailable, try again") from None
        logger.info("LLM reply via strategy %s", strategy.__name__)
        return reply
    raise AppError("chat_unavailable", "the AI model did not return a usable reply")
```
Do not catch bare `Exception`, as prior-impl does. That swallows a 401 and tries all strategies (it violates LLM-03), and it hides programming errors.

**Worst-case gateway calls:**
- Malformed path: native 1, tool 1, text 2, so 4 HTTP calls. Advance codes (4xx) are never auto-retried.
- Transport path: 1 + `max_retries` calls, then stop.
- With timeout=30 s, the worst wall time is about 4 x 30 s = 120 s. `[ASSUMED numbers]`

**Logging the winner:** the single line `LLM reply via strategy native|forced_tool|json_text` satisfies LLM-02 and success criterion 4. Tests assert it with `caplog`.

### Pattern 4: Reply schema (LLM-05)
```python
from typing import Literal
from pydantic import BaseModel, Field, field_validator

class TradeIn(BaseModel):
    ticker: str
    side: Literal["buy", "sell"]
    quantity: float                     # no gt=0: value rules are per action, in execute_trade

    @field_validator("side", mode="before")
    @classmethod
    def lower_side(cls, v):
        return v.lower() if isinstance(v, str) else v

class WatchChangeIn(BaseModel):
    ticker: str
    action: Literal["add", "remove"]    # same lower-casing validator

class LlmReply(BaseModel):
    message: str
    trades: list[TradeIn] = Field(default_factory=list)
    watchlist_changes: list[WatchChangeIn] = Field(default_factory=list)
```
- **Keep value constraints out of the schema.** `transform_schema` turns `Field(gt=0)` into `"description": "{exclusiveMinimum: 0}"` on the wire, and the SDK still validates the original model locally. `[VERIFIED: probe "quantity": {"type": "number", ..., "description": "{exclusiveMinimum: 0}"}]` The docs say a validating helper "still enforces every constraint in your code". `[CITED: platform.claude.com/docs/en/build-with-claude/structured-outputs]` So a `gt=0` field would reject the whole reply for one bad quantity, which breaks the per-action reporting of CHAT-04. `normalize_quantity` already rejects zero, negative and non-finite values with `invalid_quantity`. `[VERIFIED: backend/app/services/tickers.py:19-27]`: `if not math.isfinite(quantity) or quantity <= 0: raise AppError("invalid_quantity", "quantity must be a finite number greater than 0")`.
- **Case-insensitive enums:** the docs state that structured outputs "don't guarantee the capitalization of string enum and const values". `[CITED: structured-outputs, Invalid outputs]` The `mode="before"` lower-casing validator handles `"Buy"`. `[VERIFIED: pydantic probe: '{"side":"Buy","quantity":"2"}' -> side='buy' quantity=2.0]`
- **Extra fields** are ignored by pydantic's default config (probe: an `extra` key was accepted). On the wire the SDK adds `additionalProperties: false` for native.
- **Bad side or action** (`"hold"`) is a structural error: the reply is malformed and advances the chain. That is acceptable because the enum is in the schema the model sees.
- Optional `null` for the lists: a JSON-text model may emit `"trades": null`. Accept it with a `mode="before"` validator (`v or []`). `[ASSUMED: common model behaviour; low cost]`

Malformed shapes to test: not JSON; a JSON array; `{}` (no message); `message` as a number; `trades` as an object; a trade missing `side`; `side` `"hold"`; `quantity` `"abc"`. Shapes that must be accepted: `{"message": "x"}`; extra keys; `"Buy"`; `"trades": null`; and a negative or zero quantity, which parses but fails per action with `invalid_quantity`.

### Pattern 5: Mock mode (CHAT-07)
Recommended rule (tested this session on 25 inputs):
```python
ADD_RE = re.compile(r"\badd\s+([A-Z][A-Z.\-]{0,4})\b", re.IGNORECASE | re.ASCII)

def mock_reply(text: str) -> LlmReply:
    if "buy" in text.lower():
        return LlmReply(message=..., trades=[TradeIn(ticker="AAPL", side="buy", quantity=1)])
    match = ADD_RE.search(text)
    if match:
        ticker = match.group(1).upper()
        return LlmReply(message=..., watchlist_changes=[WatchChangeIn(ticker=ticker, action="add")])
    return LlmReply(message=FIXED_REPLY)
```
Observed results `[VERIFIED: probe this session]`:

| Input | Result | Input | Result |
|---|---|---|---|
| `add pypl` | PYPL | `address` | none |
| `ADD pypl please` | PYPL | `my address pypl` | none |
| `please add PYPL.` | PYPL (trailing dot dropped) | `adds pypl` | none |
| `add pypl, then msft` | PYPL | `add google` (6 letters) | none |
| `add msft!` | MSFT | `add ABCDEFG` | none |
| `add brk.b` / `add brk.b.` | BRK.B | `add pypl2` | none |
| `add  pypl` / `add\tpypl` | PYPL | `add 123`, `add .x`, `add` | none |
| `buy and add msft` | (buy wins) 1 AAPL | `add-pypl`, `add_pypl` | none |
| `add the` | THE (ticker-shaped; spec-conformant) | `re-add pypl` | PYPL |

Why this regex and not prior-impl's `\badd\b\s+([A-Z.\-]{1,5})(?![A-Z.\-])`:
- The prior regex matches `add pypl2` as PYPL.
- It returns `PYPL.` for `please add PYPL.`, which `normalize_ticker` accepts as a 5-character ticker, so "please add PYPL." would add a ticker named `PYPL.`.

`re.ASCII` is required. Without it, `re.IGNORECASE` lets the Kelvin sign `K` (U+212A) and the long s `ſ` match `[A-Z]`. `[VERIFIED: probe 'add KO' matched without re.ASCII and not with it]` "buy" is a plain substring check, as the rule says "containing". So "buyer" and "buyback" also buy, which follows the spec literally. Pin it in a test so it is a decision, not an accident. The `TICKER_RE` the services use is `[VERIFIED: backend/app/services/tickers.py:8]` `TICKER_RE = re.compile(r"[A-Za-z.\-]{1,5}")`, which is consistent with the token shape above.

### Pattern 6: Chat service flow
1. Route: validate the body with a pydantic `message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]`. A blank or too-long message gets the existing 400 `invalid_request`. `[VERIFIED: pydantic probe: '   ' -> string_too_short, 2001 chars -> string_too_long; validation_handler maps to invalid_request]`
2. Take `app.state.chat_lock` (an `asyncio.Lock`) for the whole handle. `db.write()` serialises single writes only. A chat spans an LLM call and several write blocks, so two overlapping chats could each run their trades and interleave their history rows. The lock costs nothing for one user. `[ASSUMED: design recommendation]`
3. Mock or real: with `llm_mock()`, call `mock_reply`. Otherwise call `check_configured()`, then context and history, then `ask()`.
4. Context: `get_portfolio(db, cache)` (cash, total, unrealized P&L, positions with `pct_change`) plus `list_watchlist(db, cache)` (ticker, price, daily change). Serialise them as JSON in the system prompt. `get_portfolio` raises `market_unavailable` (502) when a held ticker has no price (Massive only), which fails the chat. That is acceptable and consistent with `GET /api/portfolio`.
5. History: the last 20 rows, `ORDER BY created_at DESC, rowid DESC LIMIT 20`, reversed. Send `{"role", "content"}` and append the new user message. Rows are stored in user and assistant pairs, so 20 rows start with a user turn. The API merges any consecutive same-role turns: "Consecutive user or assistant turns in your request will be combined into a single turn". `[CITED: platform.claude.com/docs/en/api/messages]` Never end the list with an assistant turn; that is prefill, and the docs say "Prefilling is incompatible with JSON outputs". `[CITED: structured-outputs, Feature compatibility]`
6. Actions: for each trade, `await execute_trade(db, cache, source, t.ticker, t.quantity, t.side)`. For each change, `add_ticker(db, cache, source, w.ticker)` or `remove_ticker(db, cache, source, w.ticker)`. Catch only `AppError` and record `{"ticker", "side", "quantity", "status": "failed", "error": exc.detail}`. Signatures: `[VERIFIED: backend/app/services/watchlist.py:69-71]` `async def remove_ticker(db: Database, cache: PriceCache, source: MarketDataSource, raw: str) -> dict:`. prior-impl calls `watchlist.remove_ticker(db, source, w.ticker)`, missing `cache`, which is a TypeError on every remove against the current code. Trades fill at `cache.get_price(ticker)` inside `execute_trade`, and the schema has no price field, so an LLM-quoted price cannot leak in.
7. Store: one `async with db.write() as conn:` block inserts the user row (`actions` NULL) and the assistant row (`actions` JSON), after the actions. Columns `[VERIFIED: backend/app/db/schema.sql:38-45]`: `id TEXT PRIMARY KEY, user_id TEXT NOT NULL DEFAULT 'default', role TEXT NOT NULL, content TEXT NOT NULL, actions TEXT, created_at TEXT NOT NULL`.
8. On 503 (missing token, auth, gateway failure, malformed): store nothing and execute nothing, because the exception is raised before `run_actions`. A failed attempt does not pollute the 20-message context, and the panel keeps the typed text with the error. `[ASSUMED: discretion; consistent with LLM-05 "executes no trades"]`
9. Response: `{"message": reply.message, "actions": {"trades": [...], "watchlist_changes": [...]}}`. `GET /api/chat` returns `{id, role, content, actions (parsed JSON or null), created_at}` oldest first.

### Anti-Patterns to Avoid
- **`except Exception` around strategies:** breaks LLM-03 and hides bugs (prior-impl client.py:34-38).
- **Relying on `parsed_output is None` for malformed output:** in 2.12.0 malformed output raises; None only means there was no text block.
- **Letting the SDK read credentials from env:** an `ANTHROPIC_API_KEY` in the environment silently overrides the token.
- **Putting `gt`, `min_length` or `maxItems` constraints in the reply schema:** they are moved into descriptions, then enforced locally on the whole reply.
- **Returning `str(exc)` from SDK errors to the client:** it contains the raw gateway body (`Error code: 401 - {'type': 'error', ...}`). `[VERIFIED: probe4]` Log the class and status, and return fixed detail text.
- **Rendering model text as HTML or markdown:** only plain React text children.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| JSON Schema from the reply model | A hand-written dict | `LlmReply.model_json_schema()` (tool) and `output_format=LlmReply` (native) | The SDK transform adds `additionalProperties: false` and moves unsupported keywords |
| Reply validation | Manual key checks | `LlmReply.model_validate` / `model_validate_json` | One rule set for all three strategies |
| HTTP retry and backoff | A custom retry loop | SDK `max_retries` | Already handles 408, 409, 429, 5xx and `retry-after` |
| HTTP mocking of the SDK | Monkeypatching SDK internals | `httpx2.MockTransport` via `AsyncAnthropic(http_client=httpx2.AsyncClient(transport=...))` | Exercises the real exception mapping and `parse`. Proven this session |
| Ticker and quantity rules in chat | New validation | `execute_trade`, `add_ticker`, `remove_ticker` | Shared service functions are mandated (PLAN.md section 8) |
| Message length limits | Manual checks | `StringConstraints` on the request model | The existing 400 handler renders it |

**Key insight:** nearly all the complexity here (validation, retries, schema transformation, error typing) already exists in the SDK or the Phase 2 and 3 services. Phase 6 is glue. The glue's one real decision is the error classification table.

## Common Pitfalls

### Pitfall 1: Developer `.env` leaks into tests
**What goes wrong:** `app/config.py` calls `load_dotenv(ROOT / ".env")` at import `[VERIFIED: backend/app/config.py:8-9]`, and `.env` exists locally. A test that does not clear `ANTHROPIC_*` and `LLM_MOCK` could use the developer's real (expired) token and make a network call, or skip the missing-token path. `load_dotenv` does not override variables that are already set (`override` defaults to `False`). `[VERIFIED: inspect.signature(load_dotenv)]`
**How to avoid:** an autouse fixture in `tests/conftest.py`, next to the existing `no_massive_key` `[VERIFIED: backend/tests/conftest.py:8-11]`, that deletes `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_API_KEY`, `ANTHROPIC_BASE_URL`, `ANTHROPIC_MODEL` and `LLM_MOCK`. Tests then set what they need, and every SDK test injects a MockTransport client.
**Warning signs:** tests that are slow or flaky only on the developer's machine.

### Pitfall 2: Same-millisecond timestamps break ordering
**What goes wrong:** `now()` has coarse resolution on this Windows machine: 2000 consecutive calls gave 2 distinct values. `[VERIFIED: probe]` The user and assistant rows written in one block will usually share `created_at`.
**Evidence that this already bites:** the baseline suite has 1 failure (`tests/services/test_valuation.py::test_latest_snapshot_matches_valuation`; 343 passed, 1 failed). Three trades wrote three snapshots with an identical `recorded_at` (`10000.0`, `10200.0`, `9600.0`, all `2026-11-21T11:59:34.997212+00:00`), so `ORDER BY recorded_at DESC LIMIT 1` returned 10000.0. `[VERIFIED: tie_probe this session]`
**How to avoid:** always order chat history by `created_at, rowid` (and `DESC, rowid DESC` for the last 20).
**Planner note:** that baseline failure belongs to Phase 2 and makes "full suite green" impossible at the Phase 6 gate. Add a small fix task (order by `recorded_at DESC, rowid DESC` in the test or in the snapshot query), or record the failure as pre-existing.

### Pitfall 3: Dev proxy cuts long chats at 30 s
**What goes wrong:** the Next dev rewrite proxies with `proxyTimeout: proxyTimeout === null ? undefined : proxyTimeout || 30000` `[VERIFIED: frontend/node_modules/next/dist/server/lib/router-utils/proxy-request.js:37]`. A real LLM chat with fallbacks can exceed 30 s, and the browser then sees a failed request while the backend still executes the trades.
**How to avoid:** set `experimental: { proxyTimeout: 180000 }` in the dev branch of `next.config.ts`. The option exists in this version: `proxyTimeout: _zod.z.number().gte(0).optional(),` `[VERIFIED: next/dist/server/config-schema.js:338]`, and is passed as `config.experimental.proxyTimeout` (router-server.js:470). The value 180000 is `[ASSUMED]`. It must exceed the worst-case backend time. Plan 05-08 says "do not add any other option" to `next.config.ts`; that applies to Phase 5 only. The container is unaffected (one origin, no proxy).

### Pitfall 4: Phase 5 layout test pins the panel list
**What goes wrong:** plan 05-08 adds `frontend/__tests__/layout.test.tsx`, which asserts that the Panel titles appear in DOM order as exactly "Watchlist, Main chart, Portfolio heatmap, Portfolio value, Positions, Trade". `[CITED: 05-08-PLAN.md Task 1]` Adding a chat Panel would break it.
**How to avoid:** the Phase 6 plan edits that test to include the chat title. Alternatively, the chat sidebar can sit outside the dashboard grid that the test scans. The planner must read the executed test first.

### Pitfall 5: The gateway silently drops `output_config`
**What goes wrong:** an Anthropic-compatible gateway may ignore unknown body fields. The model then answers in free text, or in JSON by luck. The log says "native" when the schema was not actually enforced.
**How to avoid:** this is the one thing that must be verified with a real token (see Open Questions). The behaviour is still safe either way: any non-validating reply advances to the tool strategy.

### Pitfall 6: Refusal or max_tokens truncation
**What goes wrong:** `stop_reason: "refusal"` or `"max_tokens"` returns 200 with output that "might not match your schema". `[CITED: structured-outputs, Invalid outputs]` Both surface as a `ValidationError`, so they advance, and json_text then retries once.
**How to avoid:** keep `MAX_TOKENS` generous (1024 to 2048, `[ASSUMED]`) and the system prompt short. Do not ask for step-by-step reasoning in a schema field (the docs warn this triggers `reasoning_extraction` refusals).

### Pitfall 7: Trade quantity type surprises
**What goes wrong:** `quantity: float` accepts `"2"` (pydantic lax mode coerces it). That is fine. But JSON `true` would coerce to 1.0 in lax mode `[ASSUMED]`.
**How to avoid:** accept it. `normalize_quantity` bounds the value, and the money is fake.

## Code Examples

### SDK tests with no network (proven this session)
```python
# Source: probe.py run against anthropic 2.12.0 this session
import anthropic, httpx2

def message(content):
    return {"id": "msg_1", "type": "message", "role": "assistant", "model": "m",
            "content": content, "stop_reason": "end_turn", "stop_sequence": None,
            "usage": {"input_tokens": 1, "output_tokens": 1}}

def gateway(*responses):
    """A client whose transport returns queued (status, body) pairs and records requests."""
    queue, seen = list(responses), []
    def handler(request):
        seen.append(request)
        status, body = queue.pop(0)
        return httpx2.Response(status, json=body)
    client = anthropic.AsyncAnthropic(
        auth_token="test-token", base_url="http://gateway.test", max_retries=0,
        http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(handler)))
    return client, seen

ERROR = {"type": "error", "error": {"type": "x", "message": "m"}}
# native ok:        gateway((200, message([{"type": "text", "text": '{"message": "hi"}'}])))
# native 400->tool: gateway((400, ERROR), (200, message([{"type": "tool_use", "id": "t1",
#                           "name": "respond", "input": {"message": "ok"}}])))
# auth stop:        gateway((401, ERROR)) -> AppError 503, len(seen) == 1
# all malformed:    gateway(*(4 * [(200, message([{"type": "text", "text": "nope"}]))])) -> 503, len(seen) == 4
```
Assert on `seen` to prove the call counts: auth gives exactly 1 call, malformed gives exactly 4, and a transport 500 with `max_retries=0` gives exactly 1. Assert `json.loads(seen[0].content)["output_config"]["format"]["type"] == "json_schema"` to prove native sends the schema. Assert `seen[0].headers["authorization"] == "Bearer test-token"` for LLM-01.

### Service-level fake for the chat flow
Monkeypatch `app.llm.client.ask` (or have the service resolve `ask` through the module) with an `AsyncMock` that returns an `LlmReply`. Use the existing `frozen_client` fixture (AAPL at 100.0, any ticker priced on add) `[VERIFIED: backend/tests/api/conftest.py; backend/tests/conftest.py:14-46 FrozenSource]` to test:
- buy 1 AAPL executed plus buy 1,000,000 MSFT failed `insufficient_cash` in one reply (the second fails, the first stays executed)
- adding AAPL fails `duplicate_watchlist` while adding PYPL in the same reply executes
- removing PYPL when it is not listed fails `not_in_watchlist`
- a 503 from `ask` leaves `chat_messages` empty and positions unchanged

## Frontend Technical Constraints (anchored to Phase 5 plans)

All of this depends on Phase 5 landing as planned. Re-read the executed files before planning the tasks.

| Phase 5 artifact | Expected state after Phase 5 | Phase 6 action | Source |
|---|---|---|---|
| `frontend/app/page.tsx` | No `ChatPanel` import or render (`grep -c ChatPanel` == 0). `refresh` uses `Promise.allSettled` over watchlist, portfolio and history. Two-column grid `lg:grid-cols-[minmax(320px,380px)_1fr]` | Re-add `<ChatPanel onActions={refresh} />` as a docked sidebar beside the grid | `[CITED: 05-05-PLAN.md Task 1 and Task 3; 05-08-PLAN.md Task 1]` |
| `frontend/lib/api.ts` | `errorMessage(status, body)`: 400 or 404 returns detail; 502 returns MARKET_COPY; 500 returns SERVER_COPY; otherwise detail, else error code, else `HTTP n`. Fetch rejection gives NETWORK_COPY. "Keep the existing post helper and the api object keys", so `chatHistory` and `chat` remain | None, or type the return. A 503 `chat_unavailable` falls to the "otherwise detail" branch, so the token-naming detail is shown verbatim (UI-14) | `[CITED: 05-03-PLAN.md Task 3]` |
| `frontend/lib/types.ts` | Additive changes only; `Actions`, `TradeAction`, `WatchAction`, `ChatMessage` stay | Add `created_at` to `ChatMessage` if shown | `[CITED: 05-03-PLAN.md Task 2]` |
| `frontend/components/ChatPanel.tsx` | Untouched by Phase 5 ("Phase 6; do not render or touch") | Rewrite in place | `[CITED: 05-PATTERNS.md line 36]` |
| `frontend/next.config.ts` | Dev rewrite plus `compress: false` | Add `experimental.proxyTimeout` in the dev branch | `[CITED: 05-08-PLAN.md Task 2]` |
| `frontend/__tests__/layout.test.tsx` | Asserts the exact Panel title order | Update for the chat panel (Pitfall 4) | `[CITED: 05-08-PLAN.md Task 1]` |

**Scaffold ChatPanel reuse audit** `[VERIFIED: frontend/components/ChatPanel.tsx read this session]`

Reusable as-is:
- The optimistic user message
- The `loading` flag and the disabled Send button (single flight)
- `api.chat` followed by `onActions()`
- Rendering errors as text
- The `ActionLines` "Executed: / Failed:" text, which E2E depends on

Needs fixing:
- History load failure is swallowed (`.catch(() => {})`). Show an error instead.
- Action list keys collide when one reply has two identical trades. Use the index.
- There is no collapse or expand control.
- There is no `aria-live` on the log or the loading row.
- The error is not cleared on the next keystroke or send.
- `onActions` should only run after a successful reply (it already does).

E2E contract (Phase 7, already written): label `chat message`, button `Send`, test id `chat-action`, text `Executed: buy 1 AAPL`. `[VERIFIED: test/e2e/app.spec.ts:61-69]` Keep these exact.

**Refresh after a reply:** call the page's `refresh()` once after every successful reply, whether or not actions executed. It is cheap (three GETs), and a no-action reply refreshing is harmless. Watchlist adds start price tracking server-side, so new tickers appear on the next SSE tick.

**Minimal Vitest and RTL set** (`frontend/__tests__/chat.test.tsx`, `api` mocked with `vi.mock("@/lib/api")`):
1. History from `chatHistory` renders on mount, oldest first.
2. While `chat` is pending, the loading indicator shows and Send is disabled; a second submit makes no second call.
3. A reply with one executed and one failed trade shows "Executed: buy 1 AAPL" and "Failed: ..." with its error text.
4. A rejected `chat` with the token-naming message shows it in the error area. The typed message is kept, and `onActions` is not called.
5. `onActions` is called once after a successful reply.
6. The collapse toggle hides the log and input, and expanding restores them, keeping the messages.

## Security Domain

ASVS level 1, block on high. Each PLAN needs a `<threat_model>`.

### Applicable ASVS Categories
| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no (single-user, no login by design) | — |
| V3 Session Management | no | — |
| V4 Access Control | no (single user) | — |
| V5 Input Validation | yes | pydantic request model (1-2000 chars), `LlmReply` schema, `normalize_ticker`, `normalize_quantity` |
| V6 Cryptography | no | The token is sent over the SDK's HTTPS. Not stored by the app |
| V7 Error handling and logging | yes | Fixed detail strings; log the exception class and status only; never the token or the raw gateway body |
| V8 Data protection | yes (token) | The token is only in env, never in responses, logs or the frontend bundle |

### Threat Model (for the plans)
| Threat | STRIDE | Severity | Mitigation |
|---|---|---|---|
| Prompt injection in user text makes the LLM issue unwanted trades | Tampering | low (simulated money; the user is the only actor) | Every action goes through the shared validators. No price in the schema; fills at the cache price. No sell beyond holdings. Accept the residual risk; auto-execution is a locked design decision |
| Injection via stored history (old messages replayed) | Tampering | low | Same mitigations. History is the user's own text plus the model's prior replies. Reset clears it |
| An LLM directs a trade in an unknown or unpriced ticker | Tampering | low | `ensure_price` / `validate_ticker` gives `unknown_ticker` or `market_unavailable`, reported as failed per action |
| Token disclosure via logs or responses | Information disclosure | high if it happened | Never log `str(exc)` from SDK errors, request headers or the client. Fixed detail text. Tests assert the token string is absent from the response body and from caplog |
| Raw gateway or model output echoed in errors | Information disclosure | medium | The detail never includes `exc.message` or the response body |
| XSS through model text | Tampering | medium | Render as React text children only. No `dangerouslySetInnerHTML` and no markdown renderer |
| Oversized request or cost abuse | DoS | low | `max_length=2000` on the message, `max_tokens` cap, the chat lock (one chat at a time), 20-message history cap, worst case 4 gateway calls per message |
| Runaway action lists (for example 500 tiny trades) | DoS | low | Optional: cap each list at 10 in code (`maxItems` is not supported by structured outputs: "Array constraints beyond minItems of 0 or 1" are unsupported `[CITED: structured-outputs]`). Accept or cap; either is proportionate |
| SQL injection via chat content | Tampering | low | Parameterised `?` placeholders, as everywhere in `db` code |
| Double submit executes trades twice | Tampering | low | Frontend single flight (Send disabled while pending) plus the backend `chat_lock` |

## Recommended Increment Order
1. **Backend mock mode** (no SDK): `config.llm_mock()`, `llm/schema.py`, `llm/mock.py`, `services/chat.py`, `routes/chat.py`, the router in `main.py`, and the env-clearing autouse fixture. Include the missing-token 503 (LLM-04), since it is an env check only. Tests: the mock table, schema parsing, per-action failures, storage and order, 503 executes nothing.
2. **Frontend panel on mock** (after Phase 5 executes): rewrite ChatPanel, wire it into page.tsx, update the layout test, add `proxyTimeout`, add the chat tests. Manual check with `LLM_MOCK=true`.
3. **Real client, offline:** a `checkpoint:human-verify` on the package audit, then `uv add anthropic`. Add `llm/client.py` with the three strategies and the classification. MockTransport tests cover native ok, 400 to tool, tool missing block to text, text retry ok, text twice bad to 503 (4 calls), 401 and 403 stop after 1 call, 500 and connection stop, the winner log line, the Bearer header, and `output_config` sent.
4. **Real gateway** (`checkpoint:human-verify`, needs a valid token): prove native structured output, "buy 2 MSFT", a portfolio question, an auth failure with a bad token, and record the winning strategy in STATE.md.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `output_format` top-level body param (beta header `structured-outputs-2025-11-13`) | `output_config.format`; the SDK `parse(output_format=Model)` maps to it | Before 2.12.0 (the docs' "Migrating from the beta") | Do not send raw `output_format` dicts; `parse` raises `TypeError` for a mapping |
| SDK on `httpx` | SDK on `httpx2` | anthropic 2.x | Test transports must be `httpx2.MockTransport`, not `httpx.MockTransport` |
| `api_key` sent as `X-Api-Key` | Both `api_key` and `auth_token` sent as `Authorization: Bearer` (2.12.0) | Observed in 2.12.0 | Gateways expecting `x-api-key` would 401. Verify with the real gateway |

**Deprecated/outdated:** prior-impl `native()` relies on `parsed_output is None` for malformed output, which does not happen in 2.12.0.

## prior-impl Assessment

| File | Reusable | Wrong or outdated |
|---|---|---|
| `llm/schema.py` | Model shape (message, trades, watchlist_changes, defaults) | No case-insensitive enums. Use `field_validator` lower-casing |
| `llm/mock.py` | Structure; "buy" substring first | The regex matches `add pypl2` and keeps a trailing dot (`PYPL.`). Missing `re.ASCII` |
| `llm/client.py` | Three-function split; `check_configured` naming of missing vars | `except Exception` breaks LLM-03 (401 tries all strategies). `AsyncAnthropic()` reads env, so `ANTHROPIC_API_KEY` overrides the token. `parsed_output is None` assumption. `next()` without default in a coroutine. No timeout or retry control. Logs `str(exc)`, which includes the gateway body. The client is never closed |
| `services/chat.py` | Flow order (actions then store), `attempt` per-action capture, history query with the rowid tiebreak, JSON context | `remove_ticker(db, source, ...)` is missing `cache` (TypeError with the current signature). No concurrency guard. Builds item tickers with `.strip().upper()` before validation, so a malformed ticker is echoed raw |
| `routes/chat.py` | Shape | No message length or blank validation |
| `tests/api/test_chat.py` | Scenario ideas (mock buy stored, duplicate add fails, missing token) | The FakeClient bypasses SDK exception mapping. The missing-token test relies on a `client` fixture that does not clear the developer `.env` |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | The gateway returns 400, 404 or 422 (not 5xx) when it rejects `output_config` or `tools` | Pattern 3 | If it returns 500, the chain stops at native instead of falling back. Fix the classification after the first real call |
| A2 | Timeout 30 s per call, `max_retries=1`, `MAX_TOKENS` 1024-2048 | Pattern 1, Pitfall 6 | Slow replies time out (lower values) or the UI waits too long (higher values) |
| A3 | `proxyTimeout: 180000` is enough in dev | Pitfall 3 | Dev-only failed chats on slow gateways |
| A4 | Store nothing on a 503 | Pattern 6 | If the user wants failed attempts in history, add a stored error row |
| A5 | A per-app `asyncio.Lock` for chat is acceptable (a second chat waits) | Pattern 6 | A user sending two messages waits for the first. Single flight in the UI makes this rare |
| A6 | Accept `"trades": null` as empty | Pattern 4 | Without it, some text-mode replies fail as malformed |
| A7 | "buyer" or "buyback" triggering a buy in mock mode is acceptable (literal spec) | Pattern 5 | A test author may expect a word match. Pin it with a test |
| A8 | The gateway accepts `Authorization: Bearer` (the SDK's only header form in 2.12.0) | State of the Art | All real calls 401. The token was already 401 once (expired), so this is unproven |
| A9 | Phase 5 lands as planned (page.tsx, api.ts, layout test) | Frontend | Frontend tasks must be re-anchored to the executed files |

## Open Questions (must be verified with a real token)
1. **Does the gateway honour `output_config.format` with the configured model?** Verify: one real `/api/chat` with the log at INFO shows `strategy native`. Also send a request whose schema demands a field the prompt does not mention, and confirm it appears, which proves the schema is enforced and not ignored.
2. **What does the gateway return for unsupported features?** Status code and class for `output_config` and `tools` rejection. This decides A1.
3. **Does a deliberately bad token give 401 or 403** (and not 400 or 500) through the gateway? This proves LLM-03 end to end and that only one call is made.
4. **Typical latency for one chat:** confirms A2 and A3.
5. **"buy 2 MSFT" executes through `execute_trade`** and appears in `GET /api/portfolio`. A portfolio question gets an answer that uses the context numbers.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| uv | Backend | yes | 0.12.9 | — |
| Python 3.12 (backend venv) | Backend | yes (pinned via `.python-version`) | 3.12 | — |
| anthropic SDK | LLM-01..03 | not in the project (scratch-installed for probes) | 2.12.0 on PyPI | Mock mode works without it |
| Node / npm | Frontend tests | yes | 24.18.0 / 11.16.0 | — |
| Next.js | Dev proxy | yes | 16.4.6 | — |
| Valid `ANTHROPIC_AUTH_TOKEN` | Success criterion 4 | no (STATE.md: last token expired, 401) | — | MockTransport tests cover every branch. Human checkpoint for the real run |

**Missing dependencies with no fallback:** a valid gateway token, for success criterion 4 only.
**Missing dependencies with fallback:** the anthropic SDK (`uv add` in increment 3).

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework (backend) | pytest 9 with pytest-asyncio (`asyncio_mode = "auto"`), FastAPI TestClient, ruff |
| Framework (frontend) | Vitest 5, @testing-library/react 16, jsdom |
| Config file | `backend/pyproject.toml` `[tool.pytest.ini_options]`; `frontend/vitest.config.mts` (after 05-01) |
| Quick run command | `cd backend && uv run --extra dev pytest tests/llm tests/services/test_chat_service.py tests/api/test_chat_api.py -q` |
| Full suite command | `cd backend && uv run --extra dev pytest -q && uv run --extra dev ruff check app/ tests/` and `npm --prefix frontend test` |

Baseline today: 343 passed, 1 failed (`test_latest_snapshot_matches_valuation`, a timestamp tie; see Pitfall 2). `[VERIFIED: pytest run this session]`

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| CHAT-07 | Mock table (buy wins, add rules, address, fixed reply) | unit | `uv run --extra dev pytest tests/llm/test_mock_reply.py -q` | Wave 0 |
| LLM-05 / TEST-04 | Valid and malformed reply shapes | unit | `uv run --extra dev pytest tests/llm/test_reply_schema.py -q` | Wave 0 |
| LLM-02 | native ok; 400 to tool; tool missing to text; text retry; winner logged | unit (MockTransport) | `uv run --extra dev pytest tests/llm/test_llm_client.py -q` | Wave 0 |
| LLM-03 | 401 and 403 give 503 after exactly 1 call | unit (MockTransport) | same file | Wave 0 |
| LLM-05 | 4 malformed replies give 503; nothing executed or stored | unit and service | `tests/llm/test_llm_client.py`, `tests/services/test_chat_service.py` | Wave 0 |
| LLM-01 | Bearer header from env token; model from env; `output_config` sent | unit (MockTransport) | `tests/llm/test_llm_client.py` | Wave 0 |
| CHAT-04 / CHAT-05 / TEST-04 | Per-action failures do not fail the reply; others run; cache-price fill | service | `uv run --extra dev pytest tests/services/test_chat_service.py -q` | Wave 0 |
| CHAT-03 | Context contains cash, positions, watchlist prices, total; last 20 messages sent | service (capture `ask` args) | same file | Wave 0 |
| CHAT-06 | User row null actions, assistant row JSON | service and api | same file plus `tests/api/test_chat_api.py` | Wave 0 |
| CHAT-01 / CHAT-02 | POST shape; GET history oldest first with id, role, content, actions, created_at | api | `uv run --extra dev pytest tests/api/test_chat_api.py -q` | Wave 0 |
| LLM-04 | No token: 503 naming `ANTHROPIC_AUTH_TOKEN`; health, trade and watchlist still 200 | api | same file | Wave 0 |
| UI-13 | History on mount, loading, single flight, inline executed and failed, collapse | component | `npm --prefix frontend run test -- __tests__/chat.test.tsx` | Wave 0 |
| UI-14 | 503 detail shown in the panel | component | same file | Wave 0 |
| Real gateway (SC4) | Native proven, buy 2 MSFT, auth failure | manual | checkpoint with a valid token | manual-only (needs a secret) |

### Sampling Rate
- **Per task commit:** the quick run command (under 5 s).
- **Per wave merge:** the full backend suite, ruff, and the frontend suite.
- **Phase gate:** full suites green (resolve or record the pre-existing valuation failure) before `/gsd-verify-work`.

### Wave 0 Gaps
- [ ] `backend/tests/conftest.py`: autouse fixture clearing `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_API_KEY`, `ANTHROPIC_BASE_URL`, `ANTHROPIC_MODEL`, `LLM_MOCK`
- [ ] `backend/tests/llm/test_mock_reply.py`, `test_reply_schema.py`, `test_llm_client.py` (with a `gateway()` MockTransport helper)
- [ ] `backend/tests/services/test_chat_service.py`, `backend/tests/api/test_chat_api.py`
- [ ] `frontend/__tests__/chat.test.tsx`; update `frontend/__tests__/layout.test.tsx`
- [ ] Decide what to do with the pre-existing `test_latest_snapshot_matches_valuation` failure
- No framework install needed. `httpx2` comes with `anthropic` in increment 3.

## Sources

### Primary (HIGH confidence)
- Installed anthropic 2.12.0 source (scratch `uv run --no-project --with anthropic`): `_client.py` (constructor, `static_credential_from_env`, `auth_headers`), `resources/messages/messages.py` (`parse`), `lib/_parse/_response.py`, `types/parsed_message.py`, `_exceptions.py`, `_constants.py`, `_base_client._should_retry`
- Probes run this session with `httpx2.MockTransport`: headers, `output_config` body, malformed-parse exception, status-to-class mapping, connection error, tool block, missing-credential `TypeError`, error text content
- Repository code read this session: `backend/app/{config,errors,main}.py`, `app/db/{database.py,schema.sql}`, `app/services/{portfolio,watchlist,pricing,tracking,tickers,reset}.py`, `app/routes/*`, `tests/conftest.py`, `tests/api/conftest.py`, `frontend/components/ChatPanel.tsx`, `frontend/app/page.tsx`, `frontend/lib/{api,types}.ts`, `test/e2e/app.spec.ts`, Next 16.4.6 `proxy-request.js` and `config-schema.js`
- https://platform.claude.com/docs/en/build-with-claude/structured-outputs: supported models, SDK transform, unsupported keywords, invalid outputs, enum casing, prefill incompatibility

### Secondary (MEDIUM confidence)
- https://platform.claude.com/docs/en/api/messages: consecutive-turn merging, prefill
- Phase 5 plan artifacts (`05-03`, `05-05`, `05-08` PLAN, `05-PATTERNS.md`, `05-UI-SPEC.md`). These describe planned, not executed, code

### Tertiary (LOW confidence)
- Gateway behaviour (status codes for unsupported features, header acceptance). Unobserved; see Open Questions

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH. The SDK was installed and probed. The package gate says SUS (too new), so a human check is needed before adding it.
- Architecture: HIGH. Built on the read service signatures and existing patterns.
- Pitfalls: HIGH for the SDK, timestamp and proxy items (each reproduced). MEDIUM for gateway items.
- Frontend: MEDIUM. Anchored to unexecuted Phase 5 plans.

**Research date:** 2026-11-21
**Valid until:** 2026-12-05 (the SDK releases weekly; re-check `messages.parse` and the exception classes if the version moves past 2.12.x)
