---
phase: 07-container-scripts-and-e2e
plan: 04
subsystem: infra
tags: [podman, windows, persistence, sqlite, portproxy, loopback]

requires:
  - phase: 07-container-scripts-and-e2e
    provides: rebuilt image tagged finally, start_windows.ps1 and stop_windows.ps1 (plan 07-01)

provides:
  - Evidence that finally-data survives two stops and a start (cash and watchlist unchanged)
  - Evidence that stop is idempotent with nothing running and keeps finally-data
  - Evidence that two sequential starts leave exactly one finally container
  - Windows localhost:8000 health result after the user removed the foreign portproxy rule
  - Verified loopback workaround on 127.0.0.1:18000 for plan 07-05 to document

affects: [07-05 README]

actuals:
  tokens: 0
  tasks: 4
  commits: 0

tech-stack:
  added: []
  patterns: [in-container python urllib health and API probes, bounded poll loop for host health]

key-files:
  created:
    - .planning/phases/07-container-scripts-and-e2e/07-04-SUMMARY.md
  modified: []

key-decisions:
  - "Health wait used a bounded poll loop (up to 30 tries, 2 s apart, curl.exe -s --max-time 3) instead of curl --retry, because curl --retry does not retry exit 52 (observed on this machine, HTTP 200 about 5 s after start)"
  - "Persistence proof compared cash_balance and watchlist length, not snapshot counts (A-07-07)"
  - "The finally container was left running after Step G, as the plan requires unless the user asks otherwise"
  - "No repository file was edited, no git state changed, no commit made"

patterns-established:
  - "Host health check: curl.exe against localhost and 127.0.0.1 on a throwaway loopback port"

requirements-completed: [DEPLOY-02, DEPLOY-04, DEPLOY-06]

coverage:
  - id: D1
    description: "Rebuilt image runs on the existing finally-data volume on 127.0.0.1:18081 with health ok, and is stopped in under 8 s with one SSE client"
    requirement: "DEPLOY-02"
    verification:
      - kind: other
        ref: "Task 1 command on 127.0.0.1:18081 (health try 4, portfolio HTTP 200, stop 4 s)"
        status: pass
    human_judgment: false
  - id: D2
    description: "Stop run twice with nothing running exits 0 both times and keeps finally-data"
    requirement: "DEPLOY-04"
    verification:
      - kind: other
        ref: "Step A: stop_windows.ps1 twice, exit 0 and 0; podman volume exists finally-data rc 0"
        status: pass
    human_judgment: false
  - id: D3
    description: "Watchlist row written before two stops is listed after the next start, and cash balance is unchanged"
    requirement: "DEPLOY-02"
    verification:
      - kind: other
        ref: "Step C/D: QPERS listed after restart (count 1); cash_balance before 10000.0 equals after 10000.0"
        status: pass
    human_judgment: false
  - id: D4
    description: "Two sequential starts leave exactly one finally container"
    requirement: "DEPLOY-03"
    verification:
      - kind: other
        ref: "Step E: start_windows.ps1 twice, exit 0 and 0; podman ps -a --filter name=^finally$ count 1"
        status: pass
    human_judgment: false
  - id: D5
    description: "Windows host reaches the app on localhost:8000 after the user removed the foreign portproxy rule"
    requirement: "DEPLOY-06"
    verification:
      - kind: other
        ref: "Step G-2: curl.exe http://localhost:8000/api/health returned {\"status\":\"ok\"} (HTTP 200)"
        status: pass
    human_judgment: false
  - id: D6
    description: "Verified loopback workaround: rebuilt image answers health on localhost:18000 and 127.0.0.1:18000 from the Windows host"
    requirement: "DEPLOY-06"
    verification:
      - kind: other
        ref: "Step G-1: finally-probe on 127.0.0.1:18000, both URLs status ok, probe removed by name"
        status: pass
    human_judgment: false

duration: 19min
completed: 2026-11-23
status: complete
---

# Phase 7 Plan 04: Data path and Windows localhost proof

**Data survives two stops and a start on the real finally-data volume (cash and watchlist unchanged), stop and start are idempotent, and localhost:8000 answers health after the user removed the foreign portproxy rule.**

## Performance

- **Duration:** about 19 min (Task 1 started 2026-11-23T21:18:27Z; execution finished about 21:37Z)
- **Started:** 2026-11-23T21:18:27Z
- **Completed:** 2026-11-23T21:37Z
- **Tasks:** 3 run (Task 1, Task 3 after-step, Task 4 Steps A to G); Task 2 skipped
- **Files modified:** 0 repository files (this SUMMARY only)

## Accomplishments

- Rebuilt image started against the existing finally-data volume on 127.0.0.1:18081, health ok, GET /api/portfolio HTTP 200 (schema compatible, no 500, no finally-data decision needed)
- Stop run twice in sequence: exit 0 both times, finally-data kept, zero finally containers afterwards
- Persistence proof: QPERS written before two stops was still listed after the restart; cash_balance 10000.0 before and after; QPERS then removed and watchlist length returned to the pre-proof value (10)
- Two sequential starts left exactly one finally container
- User removed the portproxy rule; localhost:8000 now returns {"status":"ok"} (HTTP 200) from the Windows host
- Loopback workaround on 127.0.0.1:18000 also verified from the Windows host on both localhost and 127.0.0.1

## Task Commits

None. This plan edits no repository file and makes no commit (sequential executor, orchestrator owns commits). The plan's commit ledger is not applicable; `commits: 0` is legitimate because the plan has no code changes.

- `plan_head_before`: fb1c46b7649dbcdf9bfc129dc15bdc1526a05f51
- `plan_head_after`: fb1c46b7649dbcdf9bfc129dc15bdc1526a05f51

## Files Created/Modified

- `.planning/phases/07-container-scripts-and-e2e/07-04-SUMMARY.md` - this evidence record (only file written)

## Evidence

### Task 1 (recorded by the previous agent, not re-run)

- Plan run started 2026-11-23T21:18:27Z.
- `podman run -d --name finally-persist -p 127.0.0.1:18081:8000 -v finally-data:/app/db --env-file .env finally` exit 0; env file passed by path only.
- Health wait used a bounded poll loop (curl -s --max-time 3, 2 s apart, up to 30 tries) instead of curl --retry (reason: curl --retry does not retry exit 52; measured on this machine, HTTP 200 about 5 s after start). `"status":"ok"` on try 4 at http://127.0.0.1:18081/api/health.
- GET /api/portfolio on 127.0.0.1:18081: HTTP 200 (existing finally-data schema compatible).
- Timed `podman stop finally-persist` with one SSE client on /api/stream/prices connected 2 s: 4 s (target under 8 s; the stale image took 11 s).
- After `podman rm -f finally-persist`: container count 0; `podman volume exists finally-data` rc 0; health to 127.0.0.1:18081 returned 000.

### Task 2 (finally-data decision)

Skipped. Task 1 recorded HTTP 200 from GET /api/portfolio, not 500. No volume action was taken.

### Task 3 (portproxy rule, user decision: removed)

- Before (recorded by the previous agent, verbatim):
  ```
  Listen on ipv4:             Connect to ipv4:
  Address         Port        Address         Port
  --------------- ----------  --------------- ----------
  127.0.0.1       8000        172.24.236.194  8000
  ```
- User response: `removed`. The user ran `netsh interface portproxy delete v4tov4 listenport=8000 listenaddress=127.0.0.1` themselves from an elevated shell. The agent ran no state-changing netsh command.
- After (read-only `netsh interface portproxy show v4tov4`, re-run by the executor, rc 0): output is empty. No listen line for 127.0.0.1 port 8000 remains.

### Task 4 Steps

| Step | Action | Result |
|---|---|---|
| A | stop_windows.ps1, twice, with no finally container running | exit 0 and exit 0; both print "FinAlly stopped (data volume kept)"; `podman volume exists finally-data` rc 0; finally containers after stops: 0 |
| B | start_windows.ps1 -Build | exit 0; image rebuilt from cache; in-container health ok on try 1; finally containers: 1 |
| C | Record state before stops | QPERS listed before POST: count 0; cash_balance before = 10000.0; watchlist length before = 10; POST /api/watchlist {"ticker":"QPERS"} HTTP 200; QPERS listed after POST: count 1; both temp files non-empty |
| D | stop twice, volume check, start, compare | stop exit 0 and 0; finally-data rc 0; start exit 0; health ok on try 3; QPERS listed after restart: count 1; cash_balance after restart = 10000.0 equals before-file value 10000.0 (CASH_EQUAL) |
| D guard | Mutation of the cash comparison | First attempt compared a literal string and did not exercise the file (discarded as invalid). Second attempt overwrote /tmp/qpers_cash_before.txt with 1.0 and compared against the live cash read: mismatch detected (rc 1). The real value 10000.0 was then restored and confirmed equal to the live cash read. |
| E | start_windows.ps1 twice in a row | exit 0 and exit 0; health ok on try 3; finally containers (`ps -a`): 1 |
| F | DELETE /api/watchlist/QPERS, length check, remove temp files | DELETE HTTP 200; QPERS listed after delete: count 0; watchlist length 10 equals before-file value 10; both temp files removed (`/tmp/qpers_*` absent) |
| G-1 | finally-probe on 127.0.0.1:18000 (no volume, no env file), poll loop | `podman run -d` rc 0; http://localhost:18000/api/health: status ok on try 3; http://127.0.0.1:18000/api/health: status ok on try 1; `finally-probe` removed by name; finally-probe count afterwards 0 |
| G-2 | curl.exe http://localhost:8000/api/health | body `{"status":"ok"}`; HTTP 200 |

The `finally` container was left running after Step G (plan default); `podman ps -a` shows `finally Up`. `pm-app` and `prelegal` were not touched.

## Deviations from Plan

### Auto-fixed Issues

None. Plan steps ran as written, with the orchestrator's decisions applied:

- **Health wait used a bounded poll loop** (orchestrator decision 1) instead of `curl --retry`. Reason: curl --retry does not retry exit 52 (empty reply from server), observed on this machine with HTTP 200 about 5 s after start. Pass criteria are unchanged: the body must contain `"status":"ok"`.
- Step D guard mutation was run twice; the first run compared a literal and was not a valid test. The second run is the valid one and is the one recorded above.

No scripts, Containerfile, or repository files were changed.

## Requirement Verdicts

- **DEPLOY-02 (data survives stop and restart): met.** Evidence: QPERS written before two stops is listed after the next start; cash_balance 10000.0 before and after on the same finally-data volume; Task 1 showed the existing volume is schema-compatible (HTTP 200). Limit: the proof does not compare snapshot counts (A-07-07).
- **DEPLOY-04 (stop idempotent, keeps volume): met.** Evidence: two stops in sequence with nothing running, exit 0 both times, finally-data kept. Limit: concurrency is not proven; two stops at the same instant are not claimed safe (A-07-06). The script issues a forced remove by name.
- **DEPLOY-06 (Windows localhost reaches the app): met.** Evidence: after the user removed the foreign portproxy rule, `curl.exe http://localhost:8000/api/health` returns status ok (HTTP 200). The literal criterion (localhost:8000 works) is satisfied. Supporting evidence: the verified workaround on 127.0.0.1:18000 also answers from the host on both localhost and 127.0.0.1 (Step G-1), which plan 07-05 may document as the manual podman run line for users whose port 8000 is blocked.

DEPLOY-03 backstop (two sequential starts leave one finally container): observed in Step E, exit 0 and count 1.

## Flagged Assumptions

- **A-07-06 (stop concurrency):** not verified. Stop was verified in sequence only (Step A and Step D). Two stop runs at the same instant are not claimed safe.
- **A-07-07 (snapshot rows during the proof):** the proof ran against the live finally-data volume, so the 30-second snapshot loop may have added portfolio_snapshots rows during the proof. Only cash and watchlist were compared. Snapshot counts were not measured.

## Portproxy Outcome

Outcome: **removed** (by the user). Port 8000 on 127.0.0.1 is no longer intercepted by the foreign portproxy rule. The port, the scripts and the README-facing behavior were not changed by the executor.

## Issues Encountered

- `curl --retry` did not retry exit 52 during the health wait, so the bounded poll loop was used (see Deviations).
- The first Step D mutation check did not exercise the stored before-file; it was redone correctly (see Task 4 table).

## User Setup Required

None. The portproxy removal was performed by the user before this plan resumed.

## Next Phase Readiness

- Plan 07-05 can document the verified loopback workaround (`podman run -d --name finally-probe -p 127.0.0.1:18000:8000 finally`-style manual run on a free loopback port) as a fallback for users whose localhost:8000 is blocked.
- The `finally` container is currently running on 127.0.0.1:8000 with finally-data mounted. Stop it with `scripts/stop_windows.ps1` when no longer needed.
- Known open item: stop concurrency (A-07-06) remains unverified.

## Self-Check: PASSED

- Pin guard run before the first write: exit 0 (no output).
- Repository files edited: none. No git state changed, no commit made, no git add/checkout/restore/stash/clean run.
- Containers touched: finally-persist (created and removed in Task 1), finally (started and stopped by scripts), finally-probe (created and removed by name). No pm-app, prelegal or pm-app-data action. No prune.
- finally-data: exists (volume rc 0) at every check.
- .env: never read; passed to Podman by path only.

---
*Phase: 07-container-scripts-and-e2e*
*Completed: 2026-11-23*
