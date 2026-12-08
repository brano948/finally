---
phase: "2"
slug: "portfolio-trading-and-snapshots"
status: verified
threats_open: 0
asvs_level: 1
created: "2026-11-19"
---

# Phase 2 - Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| HTTP client to trade, portfolio and history routes | Untrusted JSON body; unauthenticated reads | ticker, quantity, side; cash and positions |
| Application to Massive upstream | Vendor exception text must stay in logs | upstream error text |
| Application to SQLite | Ticker and numbers become SQL parameters | trades, positions, snapshots |
| Lifespan to snapshot task | Background writer shares loop and write lock | portfolio totals |
| Price cache to fills and snapshots | The cache is the only price input | prices |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-02-01 | T | SQL in execute_trade | high | mitigate | Parameterised `?` placeholders; normalize_ticker runs first (services/portfolio.py, tickers.py); injection test in test_portfolio.py | closed |
| T-02-02 | T | normalize_quantity | high | mitigate | round 4 dp, `math.isfinite`, then `> 0` (services/tickers.py:22-25); test_quantity_rules | closed |
| T-02-03 | T | ticker unicode folding | medium | mitigate | `TICKER_RE.fullmatch` on the stripped string before upper() (tickers.py:14); test_ticker_normalisation | closed |
| T-02-04 | T | concurrent double-spend | high | mitigate | `db.write()` lock with reads through conn; test_concurrent_buys_cannot_overspend | closed |
| T-02-05 | I | upstream exceptions in responses | medium | mitigate | Generic 502 market_unavailable; test asserts upstream body and URL absent (test_portfolio_api.py:128-146) | closed |
| T-02-06 | D | Massive quota via arbitrary tickers | low | accept | See Accepted Risks Log | closed |
| T-02-07 | I | framework error bodies | low | mitigate | AppError, validation and HTTP handlers in errors.py:59-61; test_errors.py | closed |
| T-02-08 | S | unauthenticated trade endpoint | medium | accept | See Accepted Risks Log | closed |
| T-02-09 | D | history result size | low | mitigate | 24 h bound applied in SQL (portfolio.py:170-173); window test | closed |
| T-02-10 | I | unauthenticated reads | medium | accept | See Accepted Risks Log | closed |
| T-02-11 | T | mixed-state portfolio read | low | accept | See Accepted Risks Log | closed |
| T-02-12 | D | snapshot loop stops after a failure | low | mitigate | try/except Exception with logger.exception inside the loop (snapshots.py:16-19); test_loop_survives_failing_snapshot | closed |
| T-02-13 | T | cancellation inside write block | medium | mitigate | No await inside the write block; db.write() rolls back; shutdown tests | closed |
| T-02-14 | D | lifespan failure leaves task or DB open | medium | mitigate | finally cancels and awaits the task, stops the source, closes the DB (main.py:37-41); test_shutdown.py | closed |
| T-02-15 | I | snapshot exception text in responses | low | accept | See Accepted Risks Log | closed |
| T-02-16 | T | history integrity | medium | mitigate | Snapshot skipped while a held ticker is unpriced; value_position raises market_unavailable (portfolio.py:131,179-205); test_snapshot_startup.py | closed |
| T-02-17 | I | snapshot skip warning | low | accept | See Accepted Risks Log | closed |
| T-02-18 | D | portfolio read during market outage | low | accept | See Accepted Risks Log | closed |
| T-02-19 | T | snapshot placement in trade | medium | mitigate | insert_snapshot inside the trade transaction (portfolio.py:53); rollback test | closed |
| T-02-20 | T | fill price | medium | mitigate | `price is None or price <= 0` rejected before any write (portfolio.py:49); zero-price test | closed |
| T-02-21 | I | unexpected error response | medium | mitigate | Fixed `internal_error` body, traceback to log only (errors.py:51-54, 62); test_unexpected_error.py | closed |
| T-02-22 | D | traceback log volume | low | accept | See Accepted Risks Log | closed |
| T-02-SC | T | dependency installs | high | mitigate | No change to backend/pyproject.toml or uv.lock during Phase 02 (git diff empty) | closed |

*Status: open, closed. Only open threats at or above `high` count toward threats_open.*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-02-01 | T-02-06 | Single local user; one call per uncached ticker; 429 becomes 502 | plan-time disposition | 2026-11-19 |
| AR-02-02 | T-02-08, T-02-10 | No login by design (PLAN.md); local port | plan-time disposition | 2026-11-19 |
| AR-02-03 | T-02-11 | Assumption A11; one local user | plan-time disposition | 2026-11-19 |
| AR-02-04 | T-02-15, T-02-17, T-02-22 | Logs are server side only; no log shipping | plan-time disposition | 2026-11-19 |
| AR-02-05 | T-02-18 | Fails closed with 502; code review WR-01 notes a held ticker that never reprices also blocks a sell. Flagged for Phase 5 and the reset endpoint | plan-time disposition | 2026-11-19 |

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-11-19 | 23 | 23 | 0 | orchestrator, grep-depth (ASVS 1) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
