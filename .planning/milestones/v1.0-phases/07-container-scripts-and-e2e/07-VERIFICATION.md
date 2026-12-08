---
phase: 07-container-scripts-and-e2e
verified: 2026-11-23T22:30:00Z
status: human_needed
score: 3/5 must-haves verified
covered_files:
  - .containerignore
  - .gitattributes
  - .planning/phases/07-container-scripts-and-e2e/07-01-PLAN.md
  - .planning/phases/07-container-scripts-and-e2e/07-01-SUMMARY.md
  - .planning/phases/07-container-scripts-and-e2e/07-02-PLAN.md
  - .planning/phases/07-container-scripts-and-e2e/07-02-SUMMARY.md
  - .planning/phases/07-container-scripts-and-e2e/07-03-PLAN.md
  - .planning/phases/07-container-scripts-and-e2e/07-03-SUMMARY.md
  - .planning/phases/07-container-scripts-and-e2e/07-04-PLAN.md
  - .planning/phases/07-container-scripts-and-e2e/07-04-SUMMARY.md
  - .planning/phases/07-container-scripts-and-e2e/07-05-PLAN.md
  - .planning/phases/07-container-scripts-and-e2e/07-05-SUMMARY.md
  - Containerfile
  - README.md
  - scripts/start_mac.sh
  - scripts/start_windows.ps1
  - scripts/stop_mac.sh
  - scripts/stop_windows.ps1
  - test/e2e-containers.mjs
  - test/e2e/app.spec.ts
  - test/e2e/nokey.spec.ts
  - test/global-setup.ts
  - test/package.json
  - test/playwright.config.ts
covered_digest: "v4:sha256:94b2952263de82caca37ec0fce829f8868283660a692f222285cd4645e607a4b"
behavior_unverified: 2
overrides_applied: 0
behavior_unverified_items:
  - truth: "ROADMAP SC3: Playwright run from the host with LLM_MOCK=true passes fresh start, watchlist add/remove, buy and sell with heatmap and P&L chart updates"
    test: "cd test && npm ci && npx playwright install chromium && npm run e2e:up && npx playwright test && npm run e2e:down"
    expected: "10 tests pass (9 in project mock, 1 in project nokey); both containers removed afterwards"
    why_human: "The verifier was forbidden from starting or removing containers, so the suite was only listed (10 tests), not executed. Pass evidence is the executor's recorded run (20 passed with --repeat-each=2) and test/test-results/.last-run.json (status passed, 21:01 local), neither independently reproduced."
  - truth: "ROADMAP SC4: removing a held ticker keeps price streaming, reset, mocked chat inline trade, SSE reconnection and the missing-token case all pass"
    test: "Same full run as above; pay attention to the SSE reconnect test and the held-ticker price test"
    expected: "All pass on repeat runs. The SSE test depends on a transient 'disconnected' state (usePrices flips back after about 110 ms) and the held-ticker test on a displayed price changing within 15 s (review IN-06), so both are timing-sensitive."
    why_human: "Runtime behaviour. The assertions exist and match real test ids, but whether they pass repeatedly is only visible by running them."
re_verification: null
audit_acknowledged:
  milestone: v1.0
  at: 2026-12-08
  status: human_needed
---

# Phase 7: Container, Scripts and E2E Verification Report

**Phase Goal:** One command runs the whole app in a Podman container with persistent data, and an automated E2E suite proves the key user scenarios
**Verified:** 2026-11-23
**Status:** human_needed
**Re-verification:** No, initial verification

## Goal Achievement

The container side of the goal is achieved and was checked against live state. The E2E suite exists, is wired to real UI test ids and backend messages, and lists 10 tests. I could not re-run it, because the constraints forbid state-changing podman commands. Its pass result rests on executor-recorded runs.

### Observable Truths (ROADMAP success criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Start scripts build the image when absent or on `--build`/`-Build`, run with the `finally-data` volume, port 8000 and `--env-file .env`, print the URL, open a browser only with `--open`/`-Open`; running twice is safe; Windows `localhost:8000` works | VERIFIED | `start_mac.sh` and `start_windows.ps1` read in full. Both build only when `podman image exists finally` fails or the flag is given, remove `finally` by name, then `podman run -d --name finally -p 127.0.0.1:8000:8000 -v finally-data:/app/db --env-file .env finally`, and print the URL. Both open a browser only on the flag. A `.env` guard and exit-code checks are present. Live: `podman ps` shows `finally Up`, ports `127.0.0.1:8000->8000`, mount `finally-data:/app/db`, and `curl http://localhost:8000/api/health` returned `{"status":"ok"}`. Both scripts parse (`bash -n` ok; PowerShell AST parse errors 0, which closes the pending item in the 07-01 SUMMARY). Idempotence is proven by the 07-04 Step E log (two starts, one container), which I did not re-run. |
| 2 | After a trade, stop and start shows the same data (volume survives); stop succeeds when nothing runs; pinned Node 22 / Python 3.12 with committed `uv.lock` and `package-lock.json`; one uvicorn worker | VERIFIED | `Containerfile`: `node:22-slim`, `python:3.12-slim`, `uv:0.13.9`, `uv sync --frozen`, `DB_PATH=/app/db/finally.db`, CMD `--workers 1 --timeout-graceful-shutdown 3`. The running image `98752a31060c` carries that CMD. `backend/uv.lock`, `frontend/package-lock.json` and `test/package-lock.json` are tracked in git. The stop scripts run `podman rm -f finally` only, never touching the volume. The `finally-data` volume exists. Persistence evidence (QPERS row and cash equal after two stops and a start) is the 07-04 execution log, not re-run by me. The 07-04 SUMMARY records a mutation check that its comparison could fail. |
| 3 | Playwright from the host against the E2E container with `LLM_MOCK=true` passes: fresh start, watchlist add/remove, buy/sell with heatmap and P&L chart | PRESENT_BEHAVIOR_UNVERIFIED | `test/e2e/app.spec.ts` covers all of these with web-first assertions and no `waitForTimeout`. Every test id it uses (`status-dot`, `cash`, `main-chart`/`pnl-chart` `data-points`, `heat-*` `data-fill`, `pos-*`, `watch-*`, `trade-message`, `chat-action`, `chat-assistant`) exists in `frontend/components/*.tsx`. The mock reply text `Buying 1 AAPL for you.` exists in `backend/app/llm/mock.py`. Playwright lists 10 tests. Not executed here. The runner is `test/e2e-containers.mjs`, not `test/compose.test.yml`; see the TEST-05 note under Requirements. |
| 4 | Same suite passes for held-ticker removal, reset, mocked chat inline trade, SSE reconnect, missing-token | PRESENT_BEHAVIOR_UNVERIFIED | The tests exist. The missing-token test in `nokey.spec.ts` targets container 8002 (`LLM_MOCK=false`, no Anthropic vars). The message it expects, `missing ANTHROPIC_AUTH_TOKEN`, is produced by `check_configured()` in `backend/app/llm/client.py` and is called from `services/chat.py:110`. The SSE test uses fulfil-then-block routing. `test/test-results/.last-run.json` reads `passed` and matches the recorded 20/20 repeat run. Not executed here. |
| 5 | README is concise and covers the one-command run, the Windows note, and local development with the `/api` rewrite | VERIFIED | `README.md` is 80 lines. It has Run, Windows and Local development sections, and `BACKEND_URL` matches `frontend/next.config.ts:11`. The Tests section documents `e2e:up`, `e2e:down` and the "never point BASE_URL at port 8000" warning. The `e2e:*` scripts exist in `test/package.json`. |

**Score:** 3/5 truths verified (2 present, behavior-unverified)

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `Containerfile` | pinned multi-stage, one worker | VERIFIED | Contents read. Built image id matches the running container. |
| `.containerignore` | excludes `.env`, NUL, prior-impl, etc. | VERIFIED | `.env` is at line 2. IN-02: only the root `.env` is excluded (hardening, not a defect). |
| `.gitattributes` | `*.sh text eol=lf` | VERIFIED | Content confirmed. |
| `scripts/start_*`, `stop_*` | wrappers | VERIFIED | The mac scripts are tracked as mode 100755. All four are substantive. |
| `test/e2e-containers.mjs` | up/down for the two E2E containers | VERIFIED | Ports 8001 and 8002 on 127.0.0.1, no volume, no env-file, and cleanup limited to the two exact names. |
| `test/playwright.config.ts`, `global-setup.ts` | two projects plus health wait | VERIFIED | Matches the plan. |
| `test/e2e/app.spec.ts`, `nokey.spec.ts` | 9 + 1 tests | VERIFIED (exist, wired) | `playwright test --list` shows 10 tests. |
| `test/package-lock.json` | committed | VERIFIED | Tracked. |
| `README.md` | concise docs | VERIFIED | 80 lines. |

### Key Link Verification

| From | To | Via | Status |
|------|----|-----|--------|
| `Containerfile` | `backend/app/main.py` | CMD `uvicorn app.main:app --workers 1` | WIRED |
| start scripts | `finally-data` volume | `-v finally-data:/app/db` | WIRED (live mount confirmed) |
| `playwright.config.ts` | `global-setup.ts` | `globalSetup` | WIRED |
| specs | `MainChart`, `PnlChart`, `Heatmap` | `data-points`, `data-fill`, test ids | WIRED |
| `nokey.spec.ts` | `check_configured` message | text match | WIRED |
| `README.md` | `frontend/next.config.ts` | `BACKEND_URL` | WIRED |

### Data-Flow Trace (Level 4)

Not applicable to this phase's artifacts. The specs read real UI values that come from the backend. No hardcoded or hollow data was found.

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Live app answers health | `curl.exe http://localhost:8000/api/health` | `{"status":"ok"}` | PASS |
| Container is loopback-only with the volume | `podman inspect finally` | `127.0.0.1:8000`, mount `finally-data:/app/db` | PASS |
| Image CMD has one worker and a graceful shutdown | `podman image inspect` | `--workers 1 --timeout-graceful-shutdown 3` | PASS |
| Scripts parse | `bash -n`; PowerShell AST | 0 errors | PASS |
| E2E suite enumerates | `npx playwright test --list` | 10 tests in 2 files | PASS |
| E2E suite passes | not run (read-only constraint) | n/a | SKIP, routed to human |

### Probe Execution

No `probe-*.sh` scripts are declared or present.

### Requirements Coverage

All 12 IDs appear in plan frontmatter, and none is orphaned. REQUIREMENTS.md maps exactly DEPLOY-01 to DEPLOY-07 and TEST-05 to TEST-09 to Phase 7.

| Requirement | Source Plan | Status | Evidence |
|-------------|-------------|--------|----------|
| DEPLOY-01 | 07-01 | SATISFIED | `Containerfile` is multi-stage with Node 22 and Python 3.12, `uv sync --frozen`, and one worker on port 8000. The built image runs live. |
| DEPLOY-02 | 07-04 | SATISFIED | The volume is mounted at `/app/db` and `DB_PATH` is set. The persistence proof is the recorded 07-04 log, not re-run. |
| DEPLOY-03 | 07-01 | SATISFIED | Scripts read and live container confirmed. |
| DEPLOY-04 | 07-04 | SATISFIED, with a caveat | The stop scripts keep the volume and always exit 0. The always-succeed behavior also hides real podman failures (WR-03, open). |
| DEPLOY-05 | 07-01 | SATISFIED | Pins and tracked lockfiles confirmed. |
| DEPLOY-06 | 07-04 | SATISFIED | Live `localhost:8000` health is OK now. The user removed the foreign portproxy rule, and the README documents the 18000 workaround. |
| DEPLOY-07 | 07-05 | SATISFIED | README is 80 lines with all three topics. |
| TEST-05 | 07-02, 07-03 | PARTIAL, wording deviation | The spec and runner exist, but not as written. REQUIREMENTS.md and ROADMAP SC3 say "started by `test/compose.test.yml`". The implementation uses `e2e-containers.mjs`, a decision the user accepted and recorded in STATE. The requirement text should be updated. |
| TEST-06 | 07-03 | SATISFIED (code); run not reproduced | The specs exist and are wired. |
| TEST-07 | 07-03 | SATISFIED (code); run not reproduced | The specs exist and are wired. |
| TEST-08 | 07-03 | SATISFIED (code); run not reproduced | The spec exists and is wired. |
| TEST-09 | 07-02, 07-03 | SATISFIED (code); run not reproduced | The SSE spec and the nokey spec exist and are wired. |

### Anti-Patterns Found

I grepped the phase files for TBD, FIXME and XXX markers and found none that matter. The following are advisory findings carried over from `07-REVIEW.md`. All are open, and none blocks the goal.

| File | Finding | Severity |
|------|---------|----------|
| `test/playwright.config.ts`, `global-setup.ts` | WR-01: nothing refuses `BASE_URL` on port 8000, and every test resets the portfolio. The README warns about this, but nothing enforces it. | Warning |
| `test/e2e-containers.mjs:28` | WR-02: `-f Containerfile ..` is relative to the current directory, so it only works when run from `test/`. | Warning |
| `scripts/stop_*`, `start_*` | WR-03: errors are swallowed, so "stopped" is printed even if podman fails. | Warning |
| `test/compose.test.yml` | WR-04: the untracked file still exists and binds `8000:8000` on all interfaces. The 07-02 SUMMARY and STATE say it was deleted, but it is on disk (git status `??`). This is a discrepancy between claim and reality. It is not referenced by any script, and the README does not mention it. | Warning |
| various | IN-01 to IN-06: root user and no HEALTHCHECK, narrow `.containerignore`, no fetch timeout in `global-setup`, ports duplicated in three files, unknown flags ignored in `start_mac.sh`, a timing-dependent held-price assertion | Info |

The `NUL` file at the repository root is untracked and excluded by `.containerignore`.

### Human Verification Required

#### 1. Full Playwright run

**Test:** `cd test && npm ci && npx playwright install chromium && npm run e2e:up && npx playwright test && npm run e2e:down`. Optionally add `--repeat-each=2`.
**Expected:** 10 tests pass (9 mock, 1 nokey). Both `finally-e2e-*` containers are removed afterwards, and port 8000 is untouched.
**Why human:** The verifier could not start containers. This covers SC3, SC4 and TEST-05 to TEST-09 at runtime.

#### 2. Delete `test/compose.test.yml` (your decision)

**Test:** Confirm that the leftover untracked file should be deleted. The review notes that the plan text in `planning/PLAN.md` sections 4 and 12 still calls it the E2E mechanism.
**Expected:** The file is removed, and the REQUIREMENTS.md TEST-05 and ROADMAP SC3 wording is updated to say the runner script.
**Why human:** It is a destructive file action, and it needs your consent and a documentation decision.

#### 3. Optional spot-check of the data path

**Test:** Buy a share in the running app, run `scripts\stop_windows.ps1` then `scripts\start_windows.ps1`, and reload.
**Expected:** The same cash and position appear.
**Why human:** I did not re-run the persistence proof, to avoid changing the state of your live container.

### Gaps Summary

There are no blocking gaps, and every ID is accounted for. Two things keep the status at `human_needed`.

- The runtime pass of the E2E suite was not independently reproduced, and the 5-plan build and test gate is unset.
- The TEST-05 and ROADMAP SC3 wording about compose is stale against the accepted implementation. The leftover `test/compose.test.yml` contradicts the recorded claim that it was deleted.

The four open review warnings are advisory. WR-01 is the one worth fixing first, because a mistaken `BASE_URL` would wipe user data.

---

_Verified: 2026-11-23_
_Verifier: Claude (gsd-verifier)_
