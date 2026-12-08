---
phase: "4"
slug: "live-price-stream"
status: verified
threats_open: 0
asvs_level: 1
created: "2026-11-20"
---

# Phase 4 - Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| Browser to `GET /api/stream/prices` | Unauthenticated single-user localhost endpoint (no auth by design) | Price batches only, no user data |
| Price cache to stream | In-process, trusted | `PriceUpdate.to_dict()` entries |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-04-01 | Denial of Service | One generator per connected client | low | accept | Accepted risk R-01. Generator loop ends on `request.is_disconnected()` (`backend/app/market/stream.py:88`). | closed |
| T-04-02 | Denial of Service | uvicorn shutdown with an open SSE client | medium | mitigate | `--timeout-graceful-shutdown 2` documented in `backend/README.md:38`; live uvicorn run on 8001 stopped cleanly (04-01-SUMMARY). | closed |
| T-04-03 | Information Disclosure | Stream payload | low | mitigate | Payload built only via `PriceUpdate.to_dict()` (`stream.py:63`); `tests/api/test_stream_api.py` pins top-level keys and the five per-entry keys (`ENTRY_KEYS`). | closed |
| T-04-04 | Tampering | Process-wide `time.time` patch in test | low | mitigate | Patch confined to synchronous test bodies via monkeypatch; no sleeps in the appended class; full suite green after it. | closed |
| T-04-05 | Denial of Service | Tracked-set test against the real route | low | accept | Accepted risk R-02. In-process, temp database, finite checks. | closed |
| T-04-SC | Tampering | Package installs (plan 01) | low | mitigate | No package task; `backend/pyproject.toml` and `backend/uv.lock` unchanged during the phase (git log shows no phase commits). | closed |
| T-04-SC2 | Tampering | Package installs (plan 02) | low | mitigate | Same evidence as T-04-SC. | closed |

*Status: open, closed, open below block_on threshold (non-blocking)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| R-01 | T-04-01 | Single-user localhost app, no auth by design; no connection cap added this phase | plan 04-01 | 2026-11-20 |
| R-02 | T-04-05 | Test-only, in-process, cannot hang | plan 04-02 | 2026-11-20 |

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-11-20 | 7 | 7 | 0 | orchestrator (ASVS L1 grep-depth, register authored at plan time) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-11-20
