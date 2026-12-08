---
phase: 06-ai-chat
reviewed: 2026-11-23T00:00:00Z
depth: standard
files_reviewed: 20
files_reviewed_list:
  - backend/app/config.py
  - backend/app/llm/__init__.py
  - backend/app/llm/client.py
  - backend/app/llm/mock.py
  - backend/app/llm/schema.py
  - backend/app/main.py
  - backend/app/routes/chat.py
  - backend/app/services/chat.py
  - backend/tests/api/test_chat_api.py
  - backend/tests/conftest.py
  - backend/tests/llm/test_llm_client.py
  - backend/tests/llm/test_mock_reply.py
  - backend/tests/services/test_chat_service.py
  - frontend/components/ChatPanel.tsx
  - frontend/__tests__/chat.test.tsx
  - frontend/app/page.tsx
  - frontend/app/layout.tsx
  - frontend/__tests__/layout.test.tsx
  - frontend/__tests__/dashboard-errors.test.tsx
  - frontend/next.config.ts
findings:
  critical: 0
  warning: 6
  info: 4
  total: 10
  necessity: 0
status: issues_found
---

# Phase 6: Code Review Report

**Reviewed:** 2026-11-23
**Depth:** standard
**Files Reviewed:** 20
**Status:** issues_found

## Summary

The chat flow is well structured: the mock path, the three-strategy LLM chain, the fixed error details that never echo secrets, and the single-lock `handle` all work as designed. I found no security vulnerabilities. Credentials are passed explicitly, error details are fixed strings, and React renders all LLM text as escaped text nodes.

The weaknesses are in concurrency and in robustness against odd LLM output. The reset route does not coordinate with an in-flight chat turn. A non-finite `quantity` from the model can leave `GET /api/chat` permanently failing. Action execution only tolerates `AppError`. The production client's retry setting contradicts the "stops after one request" behaviour the tests assert. No Critical issues, but WR-01 and WR-02 deserve attention before shipping.

Necessity was assessed. `necessity-review.md` was not loaded; nothing clearly met the "cannot occur" bar, so no necessity findings are reported.

## Warnings

### WR-01: Reset does not take the chat lock, so an in-flight chat turn can write after the reset

**File:** `backend/app/routes/portfolio.py:41-45`, `backend/app/services/chat.py:123-127`, `backend/app/main.py:50`
**Issue:** `handle` holds `chat_lock` for the whole turn. That includes the LLM call, which can take tens of seconds (30s timeout per request, up to 4 requests, plus SDK retries). `POST /api/portfolio/reset` does not acquire this lock. If the user clicks Reset while a chat reply is pending, `reset_portfolio` clears positions, trades and chat messages. The pending turn then resumes and runs its trades against the freshly reset $10,000 account. It stores the user and assistant rows in the just-cleared chat history, and the trades were decided from the pre-reset portfolio context. The documented reset outcome ("clears positions, trades, snapshots and chat history") is violated.

The frontend mirrors this. `ChatPanel` refetches history on `resetKey`, but the pending `send()` later appends the user and assistant messages to the new empty list (`ChatPanel.tsx:81-85`).

**Fix:** Take the same lock in the reset route.
```python
@router.post("/reset")
async def post_reset(request: Request) -> dict:
    state = request.app.state
    async with state.chat_lock:
        return await reset_portfolio(state.db, state.source)
```
In the UI, disable Reset while `pending`, or ignore a reply that arrives after `resetKey` changed. Add a test that starts a slow mocked `ask`, resets, and asserts no rows or positions afterwards.

### WR-02: A non-finite quantity from the model can make `GET /api/chat` fail permanently

**File:** `backend/app/llm/schema.py:13`, `backend/app/services/chat.py:42,93`
**Issue:** `TradeIn.quantity` is a plain `float`. Pydantic and the JSON parsers accept `NaN` and `Infinity` tokens. `normalize_quantity` rejects the trade, so the action is recorded as `failed` with `"quantity": nan`. `store()` then writes it with `json.dumps(actions)`, which emits the non-standard literal `NaN`. `list_history` reads it back with `json.loads`, which accepts `NaN`. FastAPI/Starlette `JSONResponse` serialises with `allow_nan=False`. The failure is then:
- `POST /api/chat` returns 500 after the turn is stored.
- Every later `GET /api/chat` also returns 500 until the user resets.

The frontend then shows "Could not load earlier messages." on every load. Whether a model emits `NaN` is unlikely, but it is untrusted input to a path that persists it.

**Fix:** Reject non-finite values at the schema boundary, or record the normalised value.
```python
quantity: float = Field(allow_inf_nan=False)
```
A bad reply then fails validation and advances to the next strategy.

### WR-03: `attempt` only handles `AppError`, so one unexpected failure loses already-executed actions

**File:** `backend/app/services/chat.py:26-32,38-48`
**Issue:** The docstring says one failure never stops the rest. Any non-`AppError` exception (for example `sqlite3.Error` or an unexpected market-source error) propagates out of `run_actions`. Trades already executed earlier in the loop are real and committed, but `store()` is never reached. The user gets a 500, and the chat history has no record of trades that moved their cash. The same applies if `store()` itself fails after the actions ran.

**Fix:** Make `attempt` also catch `Exception`, log it, and return `{"status": "failed", "error": "unexpected error"}`. Alternatively wrap `run_actions` and `store` so the store always runs with whatever actions completed.

### WR-04: Production client retries, contradicting the "one request then stop" behaviour the tests lock in

**File:** `backend/app/llm/client.py:44`, `backend/tests/llm/test_llm_client.py:50-55,168-175,178-196`
**Issue:** `make_client()` sets `max_retries=1`. The SDK then retries 429/5xx/connection errors and timeouts once inside each strategy call. The tests build their own client with `max_retries=0` and assert that 429, 500, 529 and connect failures stop "after one request". They never exercise `make_client`'s real retry setting. In production a failing gateway gets two requests per attempt, and a hung gateway holds the chat lock for roughly 60s (2 x 30s) before failing. The only test touching `make_client` (`test_make_client_passes_the_token_explicitly`) does not check `max_retries`. The tests claim a behaviour production does not have.

**Fix:** Decide the intended behaviour. If no retries are wanted, set `max_retries=0`. If one retry is wanted, assert it, and drop "after one request" from the test names. Either way, add `assert client.max_retries == ...` to the `make_client` test.

### WR-05: Stale or out-of-order history responses can overwrite newer state in ChatPanel

**File:** `frontend/components/ChatPanel.tsx:51-69,80-87`
**Issue:** `fetchHistory` has no cancellation or sequence guard. After a reset, a slow earlier history response can arrive after the new one and overwrite `messages`. It also calls `setError("")`, which can silently clear a visible chat error. In `send()`, the reply is appended with `setMessages((m) => [...m, ...])` even if `resetKey` changed while pending (see WR-01). The appended rows have no `id`, and the key falls back to the array index.

**Fix:** Track a request counter in a ref and ignore results from superseded calls. Capture `resetKey` at send time and drop the reply if it changed.

### WR-06: Stored history gives the model no record of executed or failed actions

**File:** `backend/app/services/chat.py:51-58,97-103`
**Issue:** `recent_history` replays only `role` and `content`. Section 9 says action errors are included "so the LLM can inform the user", but the assistant text is written before execution. The next turn then sees "Buying 1 AAPL for you." with no sign that the trade failed (for example for insufficient cash). The model can repeat the claim or retry blindly. This is not a crash, but it undermines the design goal.

**Fix:** Append a short outcome summary to replayed assistant messages, for example `content + "\n[executed: ...; failed: buy MSFT (insufficient cash)]"`, built from the stored `actions`. Select `actions` in `recent_history`. Alternatively state in the system prompt that outcomes appear in the portfolio context.

## Info

### IN-01: Chat-driven watchlist removal can leave a removed ticker selected

**File:** `frontend/app/page.tsx:141`, `frontend/lib/selection.ts`
**Issue:** `removeTicker` calls `nextSelection` to move the selection, but `onReply={refresh}` does not. If the AI removes the selected ticker, the main chart keeps showing it until the user clicks elsewhere.
**Fix:** After a chat refresh, if `selected` is not in the returned list, apply `nextSelection`.

### IN-02: Action records echo raw LLM input, not the normalised values that were executed

**File:** `backend/app/services/chat.py:42,47`
**Issue:** The stored and displayed action uses `t.ticker` and `t.quantity` as sent (for example `" aapl"` or `0.12345`). The trade filled `AAPL` and `0.1235`. The inline confirmation can differ from the trade log. Failure details echo the unbounded raw string through `f"'{raw}' is not a valid ticker"`.
**Fix:** Use the returned trade dict (`ticker`, `quantity`) for executed actions. Truncate the raw value in failure records.

### IN-03: Layout and duplication nits

**File:** `frontend/app/page.tsx:119-139`, `backend/tests/llm/test_mock_reply.py:9-15`
**Issue:**
- The `<main>` block inside the new flex wrapper is not re-indented.
- `LLM_ENV` duplicates the list in `conftest.py`.
- `test_env_is_cleared_for_every_test` only re-tests the autouse fixture.
- Collapsing the chat leaves its `h-[360px]` or `xl:w-80` container at full size, so collapse frees no space.

**Fix:** Re-indent, import the list from `conftest`, drop the redundant test, and give the wrapper a collapsed size (or lift the collapsed state into `page.tsx`).

### IN-04: The dev-proxy timeout is shorter than the worst-case backend chat time

**File:** `frontend/next.config.ts:10`, `backend/app/llm/client.py:32-45,94`
**Issue:** `proxyTimeout: 180000` is fine for a normal reply. The worst case is 4 requests, each with up to 2 attempts of 30s, so about 240s. The dev proxy would drop the connection while the backend finishes, executes trades and stores the result. The user would see a network error for a turn that did execute. This is dev-only (production serves a static export).
**Fix:** Lower the worst case, for example `max_retries=0` or a total deadline around the strategy loop. Alternatively raise `proxyTimeout` above the worst case.

---

_Reviewed: 2026-11-23_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
