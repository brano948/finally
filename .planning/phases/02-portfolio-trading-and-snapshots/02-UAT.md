---
status: testing
phase: 02-portfolio-trading-and-snapshots
source: [02-VERIFICATION.md]
started: 2026-11-19T12:29:37Z
updated: 2026-11-19T12:29:37Z
---

## Current Test

number: 1
name: Real Ctrl+C shutdown under uvicorn
expected: |
  Log ends with application shutdown complete and no traceback or CancelledError noise
awaiting: user response

## Tests

### 1. Real Ctrl+C shutdown under uvicorn
expected: From backend/ run `uv run uvicorn app.main:app`, buy once with curl, GET /api/portfolio/history, then press Ctrl+C. The log ends with application shutdown complete and no traceback or CancelledError noise.
result: [pending]

## Summary

total: 1
passed: 0
issues: 0
pending: 1
skipped: 0
blocked: 0

## Gaps
