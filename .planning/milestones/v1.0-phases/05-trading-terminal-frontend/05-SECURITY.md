---
phase: "5"
slug: "trading-terminal-frontend"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-11-22"
---

# Phase 5 - Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| browser or scanner to static fallback | The raw request path is untrusted input and reaches the file lookup in `backend/app/frontend.py` | URL path |
| backend API to React UI | Server error detail and ticker text are rendered into the DOM | Error strings, ticker symbols |
| repository to commit | Scaffold and planning files are staged for commit | Source files, local env files |
| npm registry to build | Frontend dependencies installed from lockfile | Third-party packages |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-05-01 | Tampering | broad staging of repo-root NUL file | medium | mitigate | Explicit-path staging; `git ls-files` shows no NUL file tracked | closed |
| T-05-02 | Information Disclosure | env files committed with scaffold | high | mitigate | `frontend/.gitignore` has `.env*`; `git ls-files` shows no env file tracked | closed |
| T-05-03 | Information Disclosure | mount_frontend file branch | high | mitigate | `candidate.is_relative_to(root) and candidate.is_file()` at `backend/app/frontend.py:34`; encoded traversal test in `test_frontend.py` | closed |
| T-05-04 | Information Disclosure | /api error contract | medium | mitigate | `not is_api_path(path)` guard at `frontend.py:40`; /api 404 tests including `/api/%00` | closed |
| T-05-05 | Denial of Service | per-request static file reads | low | accept | Single-process local app, small static export | closed |
| T-05-06 | Tampering | errorMessage detail passthrough | medium | mitigate | `frontend/lib/api.ts:20-22`: detail only for 400 and 404, fixed copy for 502 and 500; `api.test.ts` | closed |
| T-05-07 | Tampering | Watchlist error paragraph | low | mitigate | React text child; zero `dangerouslySetInnerHTML` or `innerHTML` in components, app, lib | closed |
| T-05-08 | Tampering | trade message and banner text | low | mitigate | Same injection-prop count of zero | closed |
| T-05-09 | Tampering | duplicate trades from repeated clicks | low | mitigate | `TradeBar.tsx:28` early return and `disabled={pending}` on Buy and Sell; `trade.test.tsx` | closed |
| T-05-10 | Denial of Service | repeated reset requests | low | mitigate | `page.tsx:85` early return and Header `disabled={props.resetting}` | closed |
| T-05-11 | Tampering | ticker text in SVG cell labels | low | mitigate | React text children; zero injection props | closed |
| T-05-12 | Denial of Service | very large snapshot list | low | accept | Server caps history at 24 hours | closed |
| T-05-13 | Tampering | ticker text in table cells and chart labels | low | mitigate | React text children; zero injection props | closed |
| T-05-14 | Tampering | row click payload | low | accept | Click passes only the row's own ticker string | closed |
| T-05-15 | Information Disclosure | dev rewrite exposing backend | low | accept | Dev-only rewrite to localhost; production is one origin | closed |
| T-05-16 | Denial of Service | `page_for` NUL path | medium | mitigate | `"\x00" in path` early return at `frontend.py:31`; parametrized NUL tests, red then green (plan 05-09) | closed |
| T-05-17 | Repudiation | reset failure state | medium | mitigate | `RESET_ERROR` banner with `onRetry={reset}` at `page.tsx:19,111`; `dashboard-errors.test.tsx` | closed |
| T-05-18 | Information Disclosure | LoadBanner message text | low | accept | Banner renders fixed copy only | closed |
| T-05-19 | Denial of Service | duplicate reset submissions | low | mitigate | In-flight guard in `reset` and disabled Reset button; test 6 in `dashboard-errors.test.tsx` | closed |
| T-05-SC | Tampering | npm and Python supply chain | low | mitigate | `git diff b335299` over `frontend/package.json`, `package-lock.json`, `backend/pyproject.toml`, `uv.lock` is empty | closed |

*Status: open · closed · open - below high threshold (non-blocking)*
*Severity: critical > high > medium > low - only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-05-01 | T-05-05 | Single-process local app serving a small static export | plan 05-02 | 2026-11-22 |
| AR-05-02 | T-05-12 | Server caps history at the last 24 hours | plan 05-06 | 2026-11-22 |
| AR-05-03 | T-05-14 | Click passes only the row's own ticker string | plan 05-07 | 2026-11-22 |
| AR-05-04 | T-05-15 | Dev-only rewrite to localhost | plan 05-08 | 2026-11-22 |
| AR-05-05 | T-05-18 | Banner renders fixed copy only | plan 05-10 | 2026-11-22 |

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-11-22 | 20 | 20 | 0 | orchestrator, ASVS level 1 grep-depth check |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-11-22
