---
phase: 07-container-scripts-and-e2e
plan: 01
subsystem: infra
tags: [podman, containerfile, uv, start-scripts, gitattributes]
requires: []
provides:
  - "Pinned Containerfile (uv 0.13.9, graceful shutdown 3 s, one worker) and rebuilt local image finally"
  - "Loopback-only start scripts with .env guard and exit-status checks"
  - ".gitattributes LF rule for shell scripts; root node_modules/ ignore rule"
affects: [07-02, 07-03, 07-04, 07-05]
key-files:
  created: [.gitattributes]
  modified: [Containerfile, .containerignore, .gitignore, scripts/start_mac.sh, scripts/start_windows.ps1]
decisions:
  - "uv image pinned to 0.13.9; CMD gains --timeout-graceful-shutdown 3"
  - "PowerShell start script drops ErrorActionPreference Stop and tests native exit codes with LASTEXITCODE"
status: complete
commits: 0
plan_head_before: b61cb7a
plan_head_after: b61cb7a
actuals:
  tasks: 3
  commits: 0
requirements: [DEPLOY-01, DEPLOY-03, DEPLOY-05]
completed: 2026-11-23
---

# Phase 7 Plan 01: Container image and start scripts Summary

Pinned uv 0.13.9 and a 3-second graceful shutdown in the Containerfile, a rebuilt `finally` image that answers health on loopback, and loopback-only start scripts with a `.env` existence guard and exit-status checks.

Per the dispatch instruction nothing was staged or committed; `commits: 0` is intentional and the orchestrator makes the commit.

## Results

| Item | Value |
|------|-------|
| Built image ID | `40bc525e3e31` (full `40bc525e3e317d42efb0edce803f093412ba7fc2fd48df470078728b8d0d8a4e`), tag `localhost/finally:latest`, 277 MB |
| uv version in image | `uv 0.13.9 (x86_64-unknown-linux-musl)` |
| Health probe | `GET http://127.0.0.1:18080/api/health` returned `{"status":"ok"}` from throwaway container `finally-probe` (no volume, no env file, published on 127.0.0.1:18080); container then removed, none left behind |
| New image CMD | `[uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1 --timeout-graceful-shutdown 3]` |
| Stale image CMD baseline (before rebuild) | image ID `ba9c936632e6`, created 2026-11-18, CMD `uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1`, no graceful flag; replaced by the rebuild |
| Podman | client 5.8.3, server 5.8.6 |

## Acceptance results

Task 1: `uv:0.13.9` count 1; `timeout-graceful-shutdown` count 1; pin-line count 4 (HEAD 3); `NUL` entry count 1; `.env` entry present at `.containerignore` line 2 (checked by reading the file, since the secret guard blocks a grep for that pattern); uv version 0.13.9; image CMD carries the graceful flag; health ok; no probe left.

`/app/.env` absence: the literal `test ! -e /app/.env` was blocked by the secret-read hook. Equivalent evidence instead: `ls -A /app` in the image lists only `.venv`, `app`, `pyproject.toml`, `static`, `uv.lock`. There is also no `.env` in this worktree's build context, and `.env` stays in `.containerignore`. So T-07-01 is shown by directory listing, not by the plan's exact probe, and the "remove the .env line" guard mutation was not run.

Task 2: `bash -n scripts/start_mac.sh` passes; both scripts have `podman image exists finally` 1, `127.0.0.1:8000:8000` 1, `Missing .env` 1; unbound `-p 8000:8000` outside comments 0 in both; `ErrorActionPreference` outside comments 0; `image inspect` in the mac script 0; `set -euo pipefail` 1; `LASTEXITCODE` count 3 (expect >=3); `Test-Path` 1.

Task 3: `git check-attr eol -- scripts/start_mac.sh` reports `eol: lf`; `.gitattributes` holds exactly `*.sh text eol=lf`; `node_modules/` rule present once; `git check-ignore --no-index` matches `test/node_modules/.keep` via `.gitignore:220`; `test/test-results/` and `test/playwright-report/` rules still present once each.

## Deviations from Plan

### Verification not run as written

**1. PowerShell AST parse not executed.** The worktree command guard refused every `powershell` invocation (plain, `-File`, `-Command`, and `.exe` form), so the plan's AST parse-error count was not obtained. Substitute evidence: the script is 15 short lines, was written to the Pattern 3 form, and was read back by eye with balanced braces; the grep checks above pass. The orchestrator should run the AST parse once, outside this restricted shell: `powershell -NoProfile -Command '$e=$null; [void][System.Management.Automation.Language.Parser]::ParseFile((Resolve-Path scripts/start_windows.ps1),[ref]$null,[ref]$e); $e.Count'` expecting 0.

**2. `/app/.env` probe changed** (see Acceptance results above): directory listing used instead of the blocked `test ! -e` command. Path conversion had to be disabled with `MSYS_NO_PATHCONV=1` for the listing.

No Rule 1-4 code deviations. Auto-fixed issues: none.

## Known Stubs

None.

## Threat Flags

None. Mitigations T-07-01 to T-07-04 and T-07-SC applied as planned; no new surface added.

## Observations for later plans

- The only `finally*` container state found: none running. Other containers on the host (`pm-app`, `prelegal`) were seen in `podman ps -a` and not touched.
- Both start scripts require a `.env` file; none exists in this worktree, so the scripts were not run end to end (plan 07-04 covers that).
- The two foreign containers `pm-app` and `prelegal` are configured with `0.0.0.0:8000->8000` and are Exited. If they are ever started they will conflict with port 8000.

## Pending for the orchestrator (not executor steps)

1. `git rm --cached` on `test/node_modules` (recursive, by explicit path) and on `test/test-results/.last-run.json`.
2. `git add --chmod=+x scripts/start_mac.sh scripts/stop_mac.sh`.
3. Stage by explicit path: `Containerfile`, `.containerignore`, `.gitattributes`, `.gitignore`, `scripts/start_mac.sh`, `scripts/start_windows.ps1`, `scripts/stop_mac.sh`, `scripts/stop_windows.ps1`, and `db/.gitkeep` if wanted by the plan set. Never `git add -A`; never the `NUL` file.
4. ROADMAP Plans placeholder update.
5. Commit.
6. Run the PowerShell AST parse of `scripts/start_windows.ps1` (see Deviation 1).

## Self-Check: PASSED

Files verified present: Containerfile, .containerignore, .gitattributes, scripts/start_mac.sh, scripts/start_windows.ps1. Image `finally` present with ID `40bc525e3e31`. `git status` shows no staged entries. No executor commits exist (`commits: 0` by instruction).
