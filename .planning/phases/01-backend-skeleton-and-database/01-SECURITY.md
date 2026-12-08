---
phase: "1"
slug: "backend-skeleton-and-database"
status: verified
threats_open: 0
asvs_level: 1
created: "2026-11-18"
---

# Phase 1 - Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| Process environment to market factory | MASSIVE_API_KEY is read from the environment | API key (secret) |
| Network to uvicorn socket | HTTP requests reach the app on the bound address | Health request only |
| Application code to SQLite file | All SQL reaches the database engine | Tickers and trade values from later phases |
| Concurrent handlers to the connections | One write connection plus one WAL read connection | Portfolio state |
| Application to log output | Startup logs reach the operator's terminal | Source name only |
| Package index to the build | uv resolves packages and CPython | Dependencies |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-01-01 | I | factory log line | medium | mitigate | factory.py is the only key reader and logs the source name only; test_massive_source_logged_without_key | closed |
| T-01-02 | E | uvicorn bind address | low | accept | Local runs use the default 127.0.0.1. See note 1 | open - below high threshold (non-blocking) |
| T-01-03 | D | lifespan on startup failure | medium | mitigate | try/finally runs source.stop() and db.close(); test_failed_start_closes_database | closed |
| T-01-04 | T | moved Phase 2-6 code | low | mitigate | Kept in gitignored prior-impl/ (18 .py files) | closed |
| T-01-05 | T | SQL construction | high | mitigate | Every runtime query uses ? placeholders; no f-string SQL in app/; verified after the reader-connection change | closed |
| T-01-06 | D | seed and write transaction handling | medium | mitigate | COMMIT inside try, rollback only when in_transaction; three regression tests | closed |
| T-01-07 | T | UNIQUE (user_id, ticker) | medium | mitigate | schema.sql constraints; two duplicate-rejection tests | closed |
| T-01-08 | D | concurrent writers | medium | mitigate | One asyncio.Lock around the write transaction; test_concurrent_writers_serialise and test_reads_ignore_uncommitted_write_in_flight | closed |
| T-01-09 | I | MASSIVE_API_KEY in logs | high | mitigate | Factory logs source name only; test asserts key absent from caplog. Poll-failure path checked by reading massive 2.2.0, not by a test | closed |
| T-01-10 | D | connection left open after failed start | medium | mitigate | finally closes both connections; test now asserts reader and write connection are closed | closed |
| T-01-11 | D | concurrent health requests | low | accept | Constant response, no I/O | open - below high threshold (non-blocking) |
| T-01-12 | T | DB_PATH location | low | accept | Operator-set; config.py is the only reader. See note 2 | open - below high threshold (non-blocking) |
| T-01-13 | I | extra /api routes | low | mitigate | test_exactly_one_api_route | closed |
| T-01-SC | T | dependencies (plan 01-01) | low | mitigate | No dependency file touched | closed |
| T-01-SC | T | dependencies (plan 01-02) | low | mitigate | uv.lock hashes verified, lock check passes. See note 3 | open - below high threshold (non-blocking) |
| T-01-SC | T | dependencies (plan 01-03) | low | mitigate | No dependency file touched; uv lock --check clean | closed |

*Status: open - below high threshold (non-blocking)*
*Only open threats at or above `security_block_on: high` count toward `threats_open`.*

### Notes on the open low-severity rows

1. **T-01-02 acceptance reason is contradicted by untracked Phase 7 files.** The plan says only `127.0.0.1:8000` is published. `Containerfile:17` uses `--host 0.0.0.0`, and `scripts/start_mac.sh`, `scripts/start_windows.ps1` and `test/compose.test.yml` publish `8000:8000` on all interfaces. Fix with `-p 127.0.0.1:8000:8000` or reword the reason before accepting.
2. **T-01-12:** the container sets DB_PATH through `ENV` at `Containerfile:15`, not through the start script as the plan says.
3. **T-01-SC (01-02):** the plan says no [SUS] package exists, but 01-RESEARCH.md flags python-dotenv and httpx. Commit 21c0e85 added both, plus httpcore and an idna bump, with no legitimacy-audit row for idna or httpcore.

---

## Accepted Risks Log

No accepted risks. The three accept-disposition threats (T-01-02, T-01-11, T-01-12) await a human decision and are not recorded as accepted.

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-11-18 | 16 rows (14 IDs) | 12 | 4 (all low, non-blocking) | gsd-security-auditor |

Advisories: db.init() runs before the lifespan try, so a failed init leaves connections open until exit; the reader connection is not query_only, and inside write() Phase 2 code must read through the yielded conn, not db.query().

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [ ] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-11-18 (no blocking threats; 4 low-severity rows open)
