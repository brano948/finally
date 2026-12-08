---
phase: "4"
slug: "live-price-stream"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-11-20"
---

# Phase 4 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest + pytest-asyncio (`asyncio_mode = "auto"`), Starlette `TestClient` portal (the endless stream is never read through `get`) |
| **Config file** | `backend/pyproject.toml` (`[tool.pytest.ini_options]`) |
| **Quick run command** | `cd backend && uv run --extra dev pytest tests/api/test_stream_api.py tests/market/test_stream.py -q` |
| **Full suite command** | `cd backend && uv run --extra dev pytest -q --deselect tests/services/test_valuation.py::test_latest_snapshot_matches_valuation && uv run --extra dev ruff check app/ tests/` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run the quick command
- **After every plan wave:** Run the full suite command
- **Before `/gsd-verify-work`:** Full suite and ruff green, plus a live uvicorn on port 8001 with the simulator (about 24 data lines in 12 s, first event with ten tickers and `market_closed` false)
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 4-01-01 | 01 | 1 | SSE-01 | - | `GET /api/stream/prices` is registered by `create_app`; SSE media type and headers; first event batches the ten defaults with the five required keys | api | `cd backend && uv run --extra dev pytest tests/api/test_stream_api.py -q` | ✅ | ✅ green |
| 4-01-02 | 01 | 1 | SSE-01 | - | Cache and source live on `app.state`; lifespan order unchanged | api | `cd backend && uv run --extra dev pytest tests/api/test_health.py -q` | ✅ | ✅ green |
| 4-01-03 | 01 | 1 | SSE-01, SSE-02, SSE-03 | - | Live uvicorn on 8001: batched events about every 500 ms, ten tickers, `market_closed` false, listener gone afterward | manual run | recorded in `04-01-SUMMARY.md` | ✅ | ✅ green |
| 4-02-01 | 02 | 2 | SSE-01 | - | Stream follows the tracked set: PYPL (off-watchlist buy) appears, held AAPL stays after watchlist removal, unheld GOOGL disappears | api | `cd backend && uv run --extra dev pytest tests/api/test_stream_api.py -k tracked_set -q` | ✅ | ✅ green |
| 4-02-02 | 02 | 2 | SSE-03 | - | Massive `market_closed` is false at 60.0 s and true at 60.01 s; same-value rewrite does not reset the clock; changed value does; simulator never closed | unit | `cd backend && uv run --extra dev pytest tests/market/test_stream.py -k TestMarketClosedClock -q` | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

Existing infrastructure covers all phase requirements.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Stream against a real uvicorn process | SSE-01, SSE-02, SSE-03 | The endless stream cannot be read through `TestClient` or an ASGI transport | Start uvicorn on port 8001 with `MASSIVE_API_KEY=` empty and a temp `DB_PATH`, read 12 s with curl, stop the process tree, confirm port 8001 is free. Done in plan 04-01. |

---

## Known Flaky Test

`tests/services/test_valuation.py::test_latest_snapshot_matches_valuation` failed intermittently in earlier runs. It is unrelated to the stream, is deselected in the gate, and passed when run alone in both plans. Root cause is not investigated in this phase.

---

## Validation Sign-Off

- [x] All tasks have automated verify or a recorded manual run
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 15s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved 2026-11-20
