---
phase: "1"
slug: "backend-skeleton-and-database"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
created: "2026-11-18"
---

# Phase 1 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.2 + pytest-asyncio 1.3.0 (`asyncio_mode = "auto"`), Starlette `TestClient` |
| **Config file** | `backend/pyproject.toml` (`[tool.pytest.ini_options]`, `testpaths = ["tests"]`) |
| **Quick run command** | `cd backend && uv run --extra dev pytest tests/db tests/api -q` |
| **Full suite command** | `cd backend && uv run --extra dev pytest -q && uv run --extra dev ruff check app/ tests/` |
| **Estimated runtime** | ~10 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && uv run --extra dev pytest tests/db tests/api -q`
- **After every plan wave:** Run `cd backend && uv run --extra dev pytest -q && uv run --extra dev ruff check app/ tests/`
- **Before `/gsd-verify-work`:** Full suite must be green, `uv lock --check` clean, and a manual `uv run uvicorn app.main:app` plus `curl /api/health`
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

Seeded from RESEARCH.md; the planner and executor refine task IDs and commands.

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 1-XX-XX | TBD | TBD | FOUND-01 | — | Lock consistent, deps resolve | smoke | `cd backend && uv lock --check` | n/a | ✅ green |
| 1-XX-XX | TBD | TBD | FOUND-02 | — | Health returns 200 `{"status": "ok"}` | integration | `cd backend && uv run --extra dev pytest tests/api/test_health.py -q` | ✅ | ✅ green |
| 1-XX-XX | TBD | TBD | FOUND-03 | — | `DB_PATH` controls the file; created in a missing parent dir | integration | `pytest tests/api/test_health.py::test_db_created_at_db_path` | ✅ | ✅ green |
| 1-XX-XX | TBD | TBD | FOUND-04 | T-1 secrets in logs | Startup log names only the source, never a key | integration | `pytest tests/api/test_health.py::test_startup_log_names_simulator` | ✅ | ✅ green |
| 1-XX-XX | TBD | TBD | DB-01 | — | Six tables exist after init | unit | `pytest tests/db/test_database.py::test_creates_all_tables` | ✅ | ✅ green |
| 1-XX-XX | TBD | TBD | DB-02 | — | One profile at 10000.0, ten default tickers | unit | `pytest tests/db/test_database.py::test_seeds_profile_and_watchlist` | ✅ | ✅ green |
| 1-XX-XX | TBD | TBD | DB-03 | — | Re-init and reopen leave all six row counts unchanged | unit | `pytest tests/db/test_database.py::test_restart_keeps_every_row_count` | ✅ | ✅ green |
| 1-XX-XX | TBD | TBD | DB-04 | — | UNIQUE rejection on watchlist and positions; `user_id` defaults on all six tables | unit | `pytest tests/db/test_database.py -k "duplicate or defaults"` | ✅ | ✅ green |
| 1-XX-XX | TBD | TBD | DB-05 | — | `write()` serialises and rolls back | unit | `pytest tests/db/test_database.py::test_write_rolls_back_on_error` | ✅ | ✅ green |
| 1-XX-XX | TBD | TBD | TEST-01 | — | Suite and lint green | full | full suite command above | ✅ | ✅ green |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [x] `backend/tests/api/test_health.py` — health, lifespan state, `DB_PATH`, startup log (extract from `test_api.py`)
- [x] `backend/tests/db/test_database.py` — extend: tables exist, restart row counts, UNIQUE (watchlist and positions), `user_id` defaults on all six tables, concurrent-writer lock test
- [x] `backend/tests/conftest.py` — autouse `delenv("MASSIVE_API_KEY")`; drop the `event_loop_policy` fixture

Framework install: none needed.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| `uv run` starts the app with no manual setup and the log names the market source | FOUND-01, FOUND-04 | Real process start and log output | `cd backend && uv run uvicorn app.main:app --port 8000`, then `curl http://localhost:8000/api/health` and read the startup log |
| Massive client does not log the API key (assumption A4) | FOUND-04 | Needs a real key and log inspection | Start with `MASSIVE_API_KEY` set and confirm the key never appears in the log |

---

## Validation Audit

| Audit Date | Gaps found | Resolved | Escalated |
|------------|------------|----------|-----------|
| 2026-11-18 | 0 | 0 | 0 |

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 15s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** validated 2026-11-18 (10 requirements, all COVERED by passing tests; 212 tests green; no gaps to fill)
