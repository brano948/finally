---
phase: "07"
slug: "container-scripts-and-e2e"
status: draft
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
block_on: high
created: "2026-11-24"
---

# Phase 07 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| build context to image | files copied into the image; .env and secrets must not cross | env secrets (high) |
| host loopback to container | the published port must not be reachable from other hosts | portfolio and chat data (medium) |
| start script to Podman | script names and removes containers; scope must stay on finally | container and volume state (medium) |
| test package to npm registry | packages installed for the test runner come from the registry | code (high) |
| E2E host to containers | the test runner reaches the containers on loopback only | test data (low) |
| test config to env files | test config must not read or carry the Anthropic token | API token (high) |
| test runner to E2E containers | the runner posts the reset endpoint and drives the UI on loopback | test data (low) |
| BASE_URL to a running instance | a mis-set URL would reset data in the wrong instance | user portfolio (high) |
| user data volume to running container | finally-data holds the user's real portfolio | portfolio data (high) |
| host netsh portproxy to container | a foreign listen rule on 127.0.0.1:8000 decides what localhost reaches | network routing (medium) |
| README text to the reader's shell | a documented command is copied and run with the user's privileges | commands (medium) |
| .env file to the README | the README names variables only and never carries a value | API token (high) |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-07-01 | Information Disclosure | .env copied into the image | high | mitigate | `.containerignore:2` excludes `.env`; Containerfile copies only named paths (`Containerfile:3,11,13,14`) | closed |
| T-07-02 | Tampering | floating base or uv tags | medium | mitigate | uv pinned to 0.13.9 (`Containerfile:9`); `uv sync --frozen` (`Containerfile:12`); Node 22 and Python 3.12 tags. Digest pinning is residual risk A-07-02 | closed |
| T-07-03 | Elevation of Privilege | container port published beyond loopback | high | mitigate | `scripts/start_mac.sh:18` and `scripts/start_windows.ps1:14` publish `127.0.0.1:8000:8000` | closed |
| T-07-04 | Tampering | scripts remove or alter containers or volumes outside finally | medium | mitigate | scripts name only `finally` and `finally-data`; no volume removal or prune | closed |
| T-07-05 | Tampering | @playwright/test 1.65.1 supply chain | high | mitigate | `test/package-lock.json` pins 1.65.1 with sha512 integrity; install approved at 07-02 checkpoint | closed |
| T-07-06 | Tampering | podman-compose fetched through uvx | high | mitigate | option A not used; `test/e2e-containers.mjs` uses plain podman only | closed (moot) |
| T-07-07 | Elevation of Privilege | E2E container ports beyond loopback | high | mitigate | `test/e2e-containers.mjs:33` publishes `127.0.0.1:${port}:8000`. Stale untracked `test/compose.test.yml` binds `8000:8000` and is unreferenced (see Audit Notes) | closed |
| T-07-08 | Information Disclosure | E2E config carries token or env file | high | mitigate | `test/e2e-containers.mjs:34` passes only `LLM_MOCK`; test config reads only `BASE_URL` and `NOKEY_URL` | closed |
| T-07-09 | Tampering | e2e:down removes containers outside E2E names | medium | mitigate | `test/e2e-containers.mjs:19-24` removes only `finally-e2e-app` and `finally-e2e-app-nokey`; no prune | closed |
| T-07-10 | Tampering | BASE_URL set to the user's instance on port 8000 | medium | mitigate | defaults 8001 and 8002 (`test/playwright.config.ts:14,19`); E2E containers have no volume; README warns (`README.md:66`). Code guard is advisory WR-01, open | closed |
| T-07-11 | Information Disclosure | no-token spec asserts text naming an env var | low | accept | Asserts a variable name only, never a value (`test/e2e/nokey.spec.ts:14`). Recorded in Accepted Risks Log | closed (accepted) |
| T-07-12 | Tampering | executor removes or replaces finally-data | high | mitigate | no volume-removal command in `scripts/`, `test/` or `README.md`; volume predates phase | closed |
| T-07-13 | Elevation of Privilege | agent changes host portproxy without the user | medium | mitigate | no `netsh` state change in code; only documented commands in `README.md:41` | closed |
| T-07-14 | Information Disclosure | proof records user data | low | mitigate | 07-04-SUMMARY records status codes and counts only | closed |
| T-07-15 | Information Disclosure | README names a token, endpoint or secret value | medium | mitigate | `README.md:17-23` lists variable names only; no token-shaped strings found | closed |
| T-07-16 | Tampering | documented netsh delete run against the wrong rule | medium | mitigate | `README.md:41` says to list first, remove only a known stale rule, and run it yourself | closed |
| T-07-SC | Tampering | package installs in the image and test runner | high | mitigate | only `test/package*.json` changed in phase; image uses `uv sync --frozen`; `npm ci` from lock | closed |

*Status: open · closed · open — below {block_on} threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-07-01 | T-07-11 | The no-token spec asserts error text that contains an env-var name, never a value. Low severity, accepted in plan 07-03. | plan 07-03 disposition | 2026-11-24 |
| RR-07-01 | A-07-02 | Base and uv images are tag-pinned, not digest-pinned. Residual, declared in plan 07-01. | residual (not accepted by user) | 2026-11-24 |
| RR-07-02 | WR-01 | No code guard against BASE_URL pointing at port 8000. The README warning is the control. Advisory finding. | residual (not accepted by user) | 2026-11-24 |

*Accepted risks do not resurface in future audit runs.*

---

## Audit Notes

- **Unregistered flag, `test/compose.test.yml` (untracked).** Binds `8000:8000` on all interfaces. Nothing references it. If run with `podman compose`, it would expose the app beyond loopback and collide with the real `finally` container. Deleting it needs user consent; rebinding it to `127.0.0.1:8001:8000` would close the gap. Tracked as advisory WR-04.
- **INFO, T-07-01 hardening.** `.containerignore` excludes only the root `.env`. A `frontend/.env*` file would be copied. None exists. Adding `**/.env` and `**/.env.*` would close it (IN-02).
- **INFO, outside the register.** The image runs as root with no HEALTHCHECK (IN-01). The foreign `pm-app` and `prelegal` containers are bound to `0.0.0.0:8000` and are stopped; they would conflict with port 8000 if started.

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-11-24 | 17 | 17 | 0 | gsd-security-auditor (ASVS 1, block_on high) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [ ] Accepted risks documented in Accepted Risks Log (AR-07-01 written; residual RR-07-01 and RR-07-02 need your acknowledgement)
- [x] `threats_open: 0` confirmed
- [ ] `status: verified` set in frontmatter (left as draft until you approve)

**Approval:** pending
