---
status: partial
phase: 03-watchlist-and-reset
source: [03-VERIFICATION.md]
started: 2026-11-19
updated: 2026-11-19
---

## Current Test

[awaiting human testing]

## Tests

### 1. Live uvicorn smoke (03-02 Task 3)
steps: In backend/, set DB_PATH to a temp file and run `uv run uvicorn app.main:app --port 8000`. POST /api/watchlist {"ticker":"PYPL"}. POST /api/portfolio/trade buy 1 AAPL. POST /api/portfolio/reset. GET /api/portfolio and GET /api/watchlist. Ctrl+C.
expected: Reset returns 200 with cash_balance 10000.0; no positions; watchlist is the ten defaults without PYPL; log ends with "Application shutdown complete" and no traceback.
result: [pending]

## Summary

total: 1
passed: 0
issues: 0
pending: 1
skipped: 0
blocked: 0

## Gaps
