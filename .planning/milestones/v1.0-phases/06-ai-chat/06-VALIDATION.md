---
phase: "6"
slug: "ai-chat"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-11-21"
---

# Phase 6 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9 (asyncio_mode auto), FastAPI TestClient, ruff; Vitest 5 with React Testing Library |
| **Config file** | backend/pyproject.toml; frontend/vitest.config.mts (after 05-01) |
| **Quick run command** | `cd backend && uv run --extra dev pytest tests/llm tests/services/test_chat_service.py tests/api/test_chat_api.py -q` |
| **Full suite command** | `cd backend && uv run --extra dev pytest -q && uv run --extra dev ruff check app/ tests/`; `npm --prefix frontend test` |
| **Estimated runtime** | ~30 seconds |

Baseline: 343 passed, 1 failed (test_latest_snapshot_matches_valuation, timestamp tie). Fix or record as pre-existing.

---

## Sampling Rate

- **After every task commit:** quick run command
- **After every plan wave:** full suite command
- **Before verify-work:** full suites green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Requirement | Behavior | Test Type | Automated Command | File Exists |
|-------------|----------|-----------|-------------------|-------------|
| CHAT-07 | Mock rules: buy wins, whole-word add, address, fixed reply | unit | `uv run --extra dev pytest tests/llm/test_mock_reply.py -q` | yes, green |
| LLM-05, TEST-04 | Valid and malformed reply shapes | unit | `uv run --extra dev pytest tests/llm/test_reply_schema.py -q` | yes, green |
| LLM-01, LLM-02, LLM-03 | Fallback chain, 401/403 stop, bearer header, model from env | unit (MockTransport) | `uv run --extra dev pytest tests/llm/test_llm_client.py -q` | yes, green |
| CHAT-03, CHAT-04, CHAT-05, CHAT-06 | Context, per-action results, storage | service | `uv run --extra dev pytest tests/services/test_chat_service.py -q` | yes, green |
| CHAT-01, CHAT-02, LLM-04 | POST and GET shapes; missing token 503 | api | `uv run --extra dev pytest tests/api/test_chat_api.py -q` | yes, green |
| UI-13, UI-14 | History, loading, inline actions, 503 detail | component | `npm --prefix frontend run test -- __tests__/chat.test.tsx` | yes, green |

---

## Wave 0 Requirements

- [x] backend/tests/conftest.py: autouse fixture clearing ANTHROPIC_* and LLM_MOCK
- [x] backend/tests/llm/ test modules with a gateway() MockTransport helper
- [x] backend/tests/services/test_chat_service.py, backend/tests/api/test_chat_api.py
- [x] frontend/__tests__/chat.test.tsx; update frontend/__tests__/layout.test.tsx

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Native structured output, "buy 2 MSFT", auth failure on the real gateway | LLM-02, LLM-03 | Needs a valid token | Run with a valid ANTHROPIC_AUTH_TOKEN and check the strategy log line |

---

## Validation Sign-Off

- [x] All tasks have automated verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 30s
- [x] nyquist_compliant: true set in frontmatter

**Approval:** validated 2026-11-23 (backend 439 passed with one pre-existing timestamp-tie test deselected, frontend 94 passed, quick run 82 passed)

## Validation Audit 2026-11-23

| Metric | Count |
|---|---|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |
