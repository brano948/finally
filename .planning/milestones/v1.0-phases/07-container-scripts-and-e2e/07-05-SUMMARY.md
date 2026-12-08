---
phase: 07-container-scripts-and-e2e
plan: 05
subsystem: infra
tags: [readme, documentation, windows, podman, portproxy, playwright]

requires:
  - phase: 07-container-scripts-and-e2e
    provides: start and stop scripts (plan 07-01), E2E npm scripts e2e:up and e2e:down (plan 07-02), verified data path and Windows localhost proof (plan 07-04)

provides:
  - README.md at 80 lines: one-command run, Windows note, local development with the /api rewrite, E2E runner
  - Windows note written against the 07-04 Task 3 outcome "removed" and the verified Step G-1 workaround on 127.0.0.1:18000

affects: [phase 07 verification, DEPLOY-07]

actuals:
  tokens: 843      # chars/4 over the README diff against HEAD (3374 changed chars)
  tasks: 2
  commits: 0       # MEASURED: git rev-list --count 24c9936..HEAD = 0 (no commits by this executor)

tech-stack:
  added: []
  patterns: [scoped Edit calls on README.md, mutation checks on temp copies]

key-files:
  created:
    - .planning/phases/07-container-scripts-and-e2e/07-05-SUMMARY.md
  modified:
    - README.md

key-decisions:
  - "Windows note documents the portproxy outcome as conditional and does not state which outcome occurred on this machine (plan requirement)"
  - "Workaround run line is documented exactly as the plan specifies (container name finally, published on 127.0.0.1:18000)"
  - "Runner is not named in the README; the Tests section uses the npm scripts e2e:up and e2e:down only"

patterns-established: []

requirements-completed: [DEPLOY-07]

coverage:
  - id: D1
    description: "README gives the one-command run with both start and stop scripts, the -Build/--build and -Open/--open flags, http://localhost:8000, and the note that finally-data is kept"
    requirement: "DEPLOY-07"
    verification:
      - kind: other
        ref: "grep gates for scripts/ paths and flags; every named script exists in scripts/"
        status: pass
    human_judgment: false
  - id: D2
    description: "Windows note: policy bypass form, read-only show command, user-run delete command scoped to 127.0.0.1 port 8000, and the 127.0.0.1:18000 workaround"
    requirement: "DEPLOY-06"
    verification:
      - kind: other
        ref: "grep gates for portproxy delete, portproxy show, ExecutionPolicy Bypass, -p 127.0.0.1:18000:8000, localhost:18000, podman exec finally"
        status: pass
    human_judgment: false
  - id: D3
    description: "Local development names the dev-only /api rewrite and the BACKEND_URL override read by frontend/next.config.ts"
    requirement: "DEPLOY-07"
    verification:
      - kind: other
        ref: "grep gate for BACKEND_URL in README and in frontend/next.config.ts (count 1)"
        status: pass
    human_judgment: false
  - id: D4
    description: "Tests section documents the E2E runner through npm run e2e:up and e2e:down, the install steps, ports 8001 and 8002, and the BASE_URL warning sentence"
    requirement: "DEPLOY-07"
    verification:
      - kind: other
        ref: "grep gates for e2e:up, e2e:down, npm ci, playwright install, 8001, 8002, exact warning sentence; test/package.json declares both scripts"
        status: pass
    human_judgment: false
  - id: D5
    description: "README is at most 80 lines, ASCII only, has no Status section, no compose text, no token-shaped string"
    requirement: "DEPLOY-07"
    verification:
      - kind: other
        ref: "line count 80; non-ASCII count 0; Status count 0; compose count 0; token-shaped count 0"
        status: pass
    human_judgment: false

duration: about 6 min
completed: 2026-11-23
status: complete
---

# Phase 7 Plan 05: README for the one-command run, Windows note, local development and E2E runner

**README.md now documents the one-command run, a Windows note for the verified 127.0.0.1:18000 workaround, the dev-only /api rewrite, and the npm-script E2E runner, in 80 lines of ASCII.**

## Performance

- **Duration:** about 6 min (documentation only)
- **Tasks:** 2 of 2 (both edited with scoped Edit calls)
- **Files modified:** 1 (README.md); this SUMMARY is the only other file written

## Accomplishments

- Removed the stale Status section (heading, both paragraphs, WSL machine-IP advice)
- Configuration now states the .env format rules (one NAME=value per line, no quotes, no spaces) and that an empty ANTHROPIC value counts as missing
- Run section names both start scripts, both stop scripts, the flags, the URL, and that the finally-data volume is kept
- Added a `## Windows` section: 127.0.0.1 publishing, policy bypass form, read-only netsh show, user-run netsh delete scoped to listenport=8000 and listenaddress=127.0.0.1, and the 127.0.0.1:18000 workaround with the in-container check
- Local development: the `/api` dev rewrite and the BACKEND_URL override, with a note that the production build is a static export
- Tests: backend, frontend, and the E2E steps through `npm ci`, `npx playwright install chromium`, `npm run e2e:up`, `npx playwright test`, `npm run e2e:down`; ports 8001 and 8002; the exact BASE_URL warning sentence
- Layout rows for test/ and scripts/ updated; License section unchanged
- The old compose-only E2E line and the old BASE_URL default comment were removed

## Task Commits

None. The orchestrator owns commits and this executor made none. `commits: 0` is measured: `git rev-list --count 24c9936..HEAD` returned 0 at the end of the run, and HEAD was 24c9936 (the same HEAD recorded at plan start in the gitStatus snapshot).

- `plan_head_before`: 24c9936103e89f5d1915140327b80b4f58bcdd95
- `plan_head_after`: 24c9936103e89f5d1915140327b80b4f58bcdd95

## Files Created/Modified

- `README.md` - scoped edits to Configuration, Run, new Windows section, Local development, Tests, Layout (38 insertions, 19 deletions against HEAD, which includes the earlier uncommitted README edits the plan started from)
- `.planning/phases/07-container-scripts-and-e2e/07-05-SUMMARY.md` - this record

## Input Evidence the Windows Note Rests On

07-04-SUMMARY.md, read and confirmed before editing:

- Task 3 outcome: **removed** (the user ran the netsh delete themselves; the agent ran no state-changing netsh command). Post-removal read-only `netsh interface portproxy show v4tov4` output was empty.
- Step G-1 **passed** on both URLs: `http://localhost:18000/api/health` returned status ok (try 3), and `http://127.0.0.1:18000/api/health` returned status ok (try 1). The probe container was removed by name.
- Step G-2: `http://localhost:8000/api/health` returned `{"status":"ok"}`.

The README does not state which outcome occurred on this machine and does not mention this machine's rule or addresses.

## Gate Results

Line count: **80** (plan limit 80; was 70 at plan time before the Task 2 additions and the Task 1 removals and additions).

Task 1 gates (run after Task 1 edits, README at 74 lines):

| Gate | Result |
|---|---|
| `wc -l` at most 80 | 74 PASS |
| `^## Status` count = 0 | 0 PASS |
| `9 E2E tests pass` / `expired` count = 0 | 0 PASS |
| `portproxy delete` >= 1 | 1 PASS |
| `netsh interface portproxy show v4tov4` >= 1 | 1 PASS |
| `ExecutionPolicy Bypass` >= 1 | 1 PASS |
| `no quotes` >= 1 | 1 PASS |
| `counts as missing` >= 1 | 1 PASS |
| `-p 127.0.0.1:18000:8000` >= 1 | 1 PASS |
| `localhost:18000` >= 1 | 1 PASS |
| `podman exec finally` >= 1 | 1 PASS |
| token-shaped string count = 0 | 0 PASS |
| Task 1 automated phrase set | PASS (V1) |
| Task 1 automated Status/token/length set | PASS (V2) |
| Task 1 script path and flag check (`scripts\start_windows.ps1`, `scripts/start_mac.sh`, `switch]$Build`, `switch]$Open`, `--build)`, `--open)`, `localhost:18000` in 07-04 SUMMARY) | PASS (V3); all four named script paths exist in `scripts/` |

Task 2 gates (run after Task 2 edits, README at 80 lines):

| Gate | Result |
|---|---|
| `wc -l` at most 80 | 80 PASS |
| `e2e:up` >= 1 | 2 PASS |
| `e2e:down` >= 1 | 1 PASS |
| `npm ci` >= 1 | 1 PASS |
| `playwright install` >= 1 | 1 PASS |
| exact BASE_URL warning sentence >= 1 | 1 PASS |
| `BACKEND_URL` >= 1 in README | 1 PASS |
| `BACKEND_URL` count in frontend/next.config.ts = 1 | 1 PASS |
| `"e2e:up"` in test/package.json | 1 PASS |
| `"e2e:down"` in test/package.json | 1 PASS |
| `8001` >= 1 | 1 PASS |
| `8002` >= 1 | 1 PASS |
| `podman compose` count = 0 | 0 PASS |
| `BASE_URL defaults to http://localhost:8000` count = 0 | 0 PASS |
| `uv sync --extra dev` >= 1 | 1 PASS |
| `npm run dev` >= 1 | 2 PASS |
| non-ASCII count = 0 | 0 PASS (`grep -P` is available here; also checked with `LC_ALL=C grep -c '[^[:print:][:space:]]'`, 0) |
| Task 2 automated phrase set | PASS (V1) |
| Task 2 automated compose/default/non-ASCII/length/BACKEND_URL set | PASS (V2) |
| Task 2 test/package.json scripts check | PASS (V3) |

Additional check: `test/e2e-containers.mjs` (the target of `e2e:up`/`e2e:down`) publishes ports 8001 (`LLM_MOCK=true`) and 8002 (`LLM_MOCK=false`, no Anthropic variables) on `127.0.0.1:<port>:8000`, which matches the README's description of the two throwaway containers on loopback.

Mutation checks (guard sensitivity), run on temp copies under /tmp; the real README was never mutated. Each mutation made its gate fail:

| Mutation | Gate it broke | Detected |
|---|---|---|
| Append 11 lines | line count <= 80 | yes |
| Restore `## Status` | Status count = 0 | yes |
| Restore "9 E2E tests pass" | stale-claim count = 0 | yes |
| Drop `portproxy delete` line | delete command present | yes |
| Change `-p 127.0.0.1:18000:8000` to `18001` | run line present | yes |
| Append `sk-abc123` | token-shaped count = 0 | yes |
| Drop the `e2e:` lines | `e2e:up` present | yes |
| Reword the BASE_URL sentence | exact sentence present | yes |
| Append `podman compose` line | compose count = 0 | yes |
| Restore the old BASE_URL default comment | old comment count = 0 | yes |
| Drop `uv sync --extra dev` line | present | yes |
| Drop `npm run dev` line | present | yes |
| Append a non-ASCII character (c-cedilla) | non-ASCII count = 0 | yes |
| BACKEND_URL rename in a temp copy of next.config.ts (`sed` to `BACKEND_HOST`) | `BACKEND_URL` count = 1 | yes |

The temp directory was removed after the checks. Note: the first BACKEND_URL mutation attempt used a rename to `BACKEND_URLX`, which still contains the substring and so proved nothing. It was discarded and redone with a real rename to `BACKEND_HOST`, which is the check recorded above.

## Deviations from Plan

None - plan executed as written. README.md was edited only with scoped Edit calls; no Write call was used on the README.

## Issues Encountered

- `grep -P` is available on this Git Bash, so the plan's `grep -c -P` non-ASCII gate ran as written.
- The plan's `wc -l` gate uses the `tr` form; `tr` printed a portability warning for a backslash-ending pattern in one of the automated checks. The check itself passed. No effect on the result.

## Requirement Verdict

**DEPLOY-07: met (documentation).**

Evidence: README.md is 80 lines, ASCII only, and contains the one-command run (both start and stop scripts with flags and URL, volume kept), the Windows note (policy bypass, read-only show, user-run delete scoped to 127.0.0.1 port 8000, and the 127.0.0.1:18000 workaround verified by 07-04 Step G-1), the local development /api rewrite with the BACKEND_URL override (confirmed in frontend/next.config.ts), and the E2E runner through the e2e:up and e2e:down npm scripts (confirmed in test/package.json), with the BASE_URL warning.

Limits: this plan is documentation only. The commands the README documents (npm ci, playwright install, e2e:up, the netsh delete, the workaround run line) were not executed by this plan. The workaround run line was verified in 07-04 Step G-1 with a probe container and the same port; the `finally` name form was not re-run here.

DEPLOY-06 documentation portion: the workaround is documented and was verified by 07-04 Step G-1; the README does not claim which localhost outcome occurred here.

## Known Stubs

None. The README contains no placeholder text.

## Self-Check: PASSED

- README.md exists at the repository root, 80 lines, ASCII only (confirmed by the gates above).
- 07-05-SUMMARY.md written by this executor.
- Commits referenced: none created by this executor; HEAD unchanged at 24c9936.
- No files other than README.md and this SUMMARY were modified by this executor.
- No netsh, podman, git state-changing command, or .env read was run by this executor.
- test/compose.test.yml (untracked leftover) was not edited or deleted.

---
*Phase: 07-container-scripts-and-e2e*
*Completed: 2026-11-23*
