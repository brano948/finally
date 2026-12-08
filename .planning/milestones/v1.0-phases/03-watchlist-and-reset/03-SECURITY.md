---
phase: "3"
slug: "watchlist-and-reset"
status: verified
threats_open: 0
asvs_level: 1
created: "2026-11-19"
---

# Phase 3 - Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| HTTP client to POST /api/watchlist and DELETE /api/watchlist/{ticker} | Untrusted ticker in body and path | ticker string |
| Backend to Massive via validate_ticker | Provider response and exceptions enter ensure_price | upstream error text |
| Service to SQLite | Ticker values and the user id reach SQL | watchlist rows, reset deletes |
| HTTP client to POST /api/portfolio/reset | Unauthenticated destructive call | none (no request data) |
| Reset to market source and snapshot loop | Tracked set changes after commit; shared write lock | tracked tickers |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-03-01 | T | SQL in add_ticker and remove_ticker | high | mitigate | normalize_ticker first, `?` parameters only (services/watchlist.py:52,76,60-63,81-83); test_add_malformed_raises_invalid_ticker, test_delete_malformed_returns_400_invalid_ticker | closed |
| T-03-02 | T | normalize_ticker lookalike or padded input | medium | mitigate | ASCII-only fullmatch before upper() (services/tickers.py:8,13-16); test_tickers.py | closed |
| T-03-03 | I | ensure_price error reached from POST | medium | mitigate | Fixed 502 detail, upstream text logged only (services/pricing.py:20-22, errors.py:35-37); test_post_massive_error_returns_502_without_upstream_text | closed |
| T-03-04 | T | duplicate add race | medium | mitigate | In-lock re-check (watchlist.py:58-59) plus UNIQUE(user_id, ticker) (schema.sql:12). See Audit Notes | closed |
| T-03-05 | T, D | tracked set vs watchlist and positions | medium | mitigate | sync_tracked in finally after the write block (watchlist.py:56-65,77-85); test_failed_add_untracks_new_ticker, test_remove_untracks_ticker_without_position | closed |
| T-03-06 | D | watchlist flood or Massive call budget | low | accept | See Accepted Risks Log | closed |
| T-03-07 | I | default error bodies on the reset path | low | mitigate | 405 mapped to the error envelope (errors.py:45-48); test_reset_route_is_post_only_with_error_envelope | closed |
| T-03-08 | T | partial reset | high | mitigate | Deletes, cash update and seed in one db.write() block (services/reset.py:18-25); test_reset_rolls_back_when_seed_fails | closed |
| T-03-09 | T | SQL built from the table list | high | mitigate | Table names only from the CLEARED constant, user id bound as `?` (reset.py:12,19-20) | closed |
| T-03-10 | T, E | unauthenticated reset endpoint | medium | accept | See Accepted Risks Log | closed |
| T-03-11 | T | reset interleaving with snapshot loop or trade | low | mitigate | Single write lock, no await inside the reset block (database.py:39,91; reset.py:18-25) | closed |
| T-03-12 | T, D | tracked set after reset | medium | mitigate | sync_tracked in finally (reset.py:26-27); test_reset_restores_watchlist_and_tracking | closed |

*Status: open, closed. Only open threats at or above `high` count toward threats_open.*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-03-01 | T-03-06 | Single local user, no login by design (PLAN.md); no rate limit; a repeat add of a cached ticker makes no provider call | plan-time disposition | 2026-11-19 |
| AR-03-02 | T-03-10 | Assumption A6: reset has no auth in a single-user local app. Revisit only if the port is exposed beyond localhost | plan-time disposition | 2026-11-19 |

---

## Audit Notes

Non-blocking observations from the auditor, not open threats:

- T-03-04: no test reaches the in-lock re-check directly; both duplicate tests are rejected by the early read-only check. UNIQUE(user_id, ticker) still prevents a duplicate row. Under a real race the loser would likely get 500 `internal_error` instead of 400 `duplicate_watchlist`.
- T-03-12: in `test_reset_rolls_back_when_seed_fails` the tracked-set assertion would hold without the `finally`; `test_reset_restores_watchlist_and_tracking` is the test that proves the re-sync.

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-11-19 | 12 | 12 | 0 | gsd-security-auditor (ASVS 1, block_on high); 43 mitigation tests passed |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-11-19
