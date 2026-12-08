---
phase: "6"
slug: "ai-chat"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-11-23"
---

# Phase 6 - Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| browser to /api/chat | User message text enters the backend; reply and actions return | Chat text, action records |
| backend to LLM gateway | Prompt and portfolio context leave; model output returns | Auth token, model JSON |
| model output to trade engine | Model-chosen trades and watchlist changes are executed | Tickers, sides, quantities |
| model and server error text to DOM | Reply text and 503 detail are rendered in the chat panel | Strings |
| repository to commit | Secrets and dependency manifests staged | .env, lockfiles |
| dev proxy | Next.js rewrite forwards /api to localhost | HTTP |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-6-01 | Tampering | LlmReply parsing | low | mitigate | `llm/schema.py` Literals reject wrong shapes; per-action validation in shared services | closed |
| T-6-02 | Denial of Service | mock add regex | low | accept | Token bounded `{0,4}`, no nested quantifier, input capped at 2000 | closed |
| T-6-03 | Spoofing | env leakage into tests | low | mitigate | Autouse `clear_llm_env` in `tests/conftest.py:14-27` | closed |
| T-6-04 | Tampering | model-driven trades | low | accept | Simulated money; no price in schema; fills at cache price via `execute_trade` | closed |
| T-6-05 | Information Disclosure | 503 detail and error body | medium | mitigate | Fixed detail strings, `from None`, fixed 500 body; tests in `test_chat_api.py`, `test_llm_client.py` | closed |
| T-6-06 | Tampering | double submit (server) | low | mitigate | `chat_lock` held in `services/chat.py:123-127`; test in `test_chat_service.py` | closed |
| T-6-07 | Tampering | SQL injection | low | mitigate | Parameterised inserts and selects in `services/chat.py` | closed |
| T-6-08 | Information Disclosure | SDK error text in logs | high | mitigate | Only status code and exception class logged (`llm/client.py:124-134`) | closed |
| T-6-09 | Spoofing | ANTHROPIC_API_KEY override | medium | mitigate | `auth_token=` passed explicitly (`client.py:41`); tests assert Bearer and no api key | closed |
| T-6-10 | Denial of Service | slow or looping gateway | medium | mitigate | 30 s timeout, `max_retries=1`, bounded strategy chain, chat lock | closed |
| T-6-11 | Tampering | malformed model output | medium | mitigate | Every strategy returns a validated `LlmReply`; actions run only after validation | closed |
| T-6-12 | Information Disclosure | token in STATE, summaries, history | high | mitigate | Token-shape scans of files and git history found nothing | closed |
| T-6-13 | Tampering | committing .env | high | mitigate | `.env` gitignored (`.gitignore:138`) and untracked | closed |
| T-6-14 | Tampering | model text as markup | medium | mitigate | React text children; zero injection props in frontend | closed |
| T-6-15 | Tampering | double submit (client) | low | mitigate | Early return, `readOnly`, disabled Send; `chat.test.tsx` | closed |
| T-6-16 | Denial of Service | dev proxy 30 s cut | low | mitigate | `experimental.proxyTimeout: 180000` in dev arm | closed |
| T-6-17 | Information Disclosure | timeout reaching production | low | mitigate | Option only in the dev arm of `next.config.ts` | closed |
| T-6-SC | Tampering | supply chain (plans 06-01 to 06-06) | low to medium | mitigate / accept | 06-03 added `anthropic` only (human-approved, 9 packages in its closure, pypi registry, hashes locked); other plans changed no manifest | closed |

*Status: open · closed · open - below high threshold (non-blocking)*
*Severity: critical > high > medium > low - only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-06-01 | T-6-02 | Mock regex has a bounded token and no nested quantifier; input capped at 2000 | plan 06-01 | 2026-11-22 |
| AR-06-02 | T-6-04 | Simulated money, single user; trades validated and filled at the cache price; auto-execution is a locked design decision | plan 06-02 | 2026-11-22 |
| AR-06-03 | T-6-SC (06-04) | No package installed in plan 06-04 | plan 06-04 | 2026-11-22 |

---

## Non-blocking observations

Weighed from 06-REVIEW.md; none changes a threat status. WR-01 (reset takes no chat lock) leaves T-6-06 intact but allows stale-intent trades after a reset. WR-02 (NaN quantity) cannot execute a trade but can make `GET /api/chat` return 500 until reset. WR-03 loses the chat record of already-executed actions after an unexpected error. WR-04 (`max_retries` not asserted by a test) is a test gap on T-6-10. Gap on T-6-14: the planned test pinning the absence of injection props does not exist; only the grep gate does. Limit: `.env` was not read, so the real token could not be compared against scan results.

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-11-23 | 23 | 23 | 0 | gsd-security-auditor, ASVS level 1 |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-11-23
