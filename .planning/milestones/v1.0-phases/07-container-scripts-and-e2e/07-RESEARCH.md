# Phase 7: Container, Scripts and E2E - Research

**Researched:** 2026-11-23
**Domain:** Podman multi-stage image, start/stop wrappers (bash + PowerShell), Windows/WSL port forwarding, Playwright E2E against a compose-started container
**Confidence:** HIGH for the Containerfile, scripts, port behaviour and test audit (all probed on this machine); MEDIUM for the compose runner (needs a user decision)

## Summary

The draft scaffold is close, but five defects would fail the success criteria:

1. **`start_windows.ps1` cannot build under Windows PowerShell 5.1.** It sets `$ErrorActionPreference = "Stop"`, then runs `podman image inspect finally *> $null`. On PS 5.1, redirected native stderr becomes a terminating error, so the script dies before it reaches the build step (verified, exit 1). pwsh 7 does not throw.
2. **Neither shell stops on a failed `podman run`.** A missing `.env` prints the podman error, and the script still prints "FinAlly is running".
3. **The default `-p 8000:8000` publish does not reach `localhost` on Windows.** `wslrelay` binds only `[::1]:PORT`. `localhost` resolves to `::1` first, and the relay resets the connection. Publishing `-p 127.0.0.1:PORT:8000` makes `wslrelay` bind IPv4 loopback, and `localhost` then works in curl, Chromium and PowerShell (verified on port 18080).
4. **On this machine, host port 8000 is held by a pre-existing `netsh portproxy` rule** (`127.0.0.1:8000 -> 172.24.236.194:8000`, owned by svchost/iphlpsvc). An explicit `127.0.0.1:8000` publish therefore cannot bind IPv4. Making `http://localhost:8000` work here needs that rule deleted, which is a **user decision** (admin, machine change).
5. **Several E2E tests are broken or too weak against the real code:**
   - The P&L test needs more than one snapshot, but reset clears all snapshots, so after one buy the count is 1 and the poll fails at the default 5 s.
   - `money()` reads `--` as NaN before the portfolio loads.
   - The SSE test's first assertion is already true before any drop (the initial status is `reconnecting`), so it does not prove a drop occurred.
   - The missing-token scenario has no test.

`podman compose` has no provider here. `uvx podman-compose@1.6.0` runs the compose file with no global install and no backend dependency change. It needs **user approval**, because it fetches a PyPI tool and the legitimacy seam rates it SUS.

The image itself is sound: `uv sync --frozen --no-dev --no-install-project` works without the README, `schema.sql` lives inside `backend/app/db/`, `next build` emits `out/` with no rewrites, and the build peaks at about 1.1 GB. The VM reports 15.8 GiB of RAM despite the "2 GiB" machine setting, so memory is not the constraint.

**Primary recommendation:**
- Publish on `127.0.0.1` in both scripts and in the compose file.
- Swap the PowerShell existence check to `podman image exists` and check `$LASTEXITCODE` after the build and run steps.
- Pin the `uv` image.
- Run E2E on host ports 8001 (mock) and 8002 (no token) as two services from one image, selected by two Playwright projects.
- Get two user decisions before execution: the compose runner, and the portproxy rule.

## Project Constraints (from CLAUDE.md)

| Directive | Source | Impact on this phase |
|-----------|--------|----------------------|
| Be simple, work incrementally, validate each increment | global CLAUDE.md | One file per task; fast check per task, heavy checks at the wave gate |
| Use the latest APIs as of now | global CLAUDE.md | Playwright 1.65.1 (latest), Node 22 LTS image, uv image pinned to the current release |
| `uv` only: `uv run`, `uv add`, never pip/python3 | global CLAUDE.md | Container uses `uv sync`; no pip; compose runner via `uvx` only if approved |
| No overengineering, no defensive code | global CLAUDE.md | Thin scripts (PLAN §11); one `.env` existence check is justified because the podman error is confusing |
| Root cause before fixes, prove with evidence | global CLAUDE.md | Port and PowerShell findings below are probe-proven |
| No emojis in code, prints or logs | global CLAUDE.md | Script messages are plain text |
| README concise | global + PLAN | README stays at about 70 lines |
| Never read `.env`; no git writes; no Python dependency changes; no global installs; no machine config changes | orchestrator hard constraints | The portproxy deletion and the compose provider are user checkpoints |
| Single process, one uvicorn worker; Node 22 and Python 3.12 pinned; lockfiles committed; no root compose file | PLAN §11 | Kept |
| `test/compose.test.yml` starts the app container only; Playwright runs from the host; `LLM_MOCK=true` by default | PLAN §4, §12 | Two app services from one image (no browser container) |

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| DEPLOY-01 | Multi-stage Containerfile; Node 22 builds export; Python 3.12 slim installs from uv.lock; one uvicorn worker on 8000 | §A1 audit: draft works; add the uv pin and `--timeout-graceful-shutdown`; add `NUL` to `.containerignore` |
| DEPLOY-02 | SQLite in named volume `finally-data` at `/app/db`; survives stop/start | §A4, §B14 persistence procedure; old-volume schema risk (A7) |
| DEPLOY-03 | Start scripts: build when absent or with `--build`/`-Build`, volume, port, `--env-file .env`, print URL, `--open`/`-Open` | §B5: PS 5.1 bug, `$LASTEXITCODE` checks, `.env` check, `127.0.0.1` publish |
| DEPLOY-04 | Stop scripts: stop+remove, keep volume, succeed with nothing running | §B5: drafts already correct (verified `rm -f` on a missing container exits 0, no stderr) |
| DEPLOY-05 | Node 22, Python 3.12 pinned; uv.lock and package-lock.json committed | §A2: tags verified; both lockfiles tracked |
| DEPLOY-06 | Windows `http://localhost:8000` reaches container, or README documents a verified workaround | §C8: `127.0.0.1` publish fixes it; this machine's portproxy rule blocks 8000 (user decision) |
| DEPLOY-07 | README: one-command run, Windows note, local dev with `/api` rewrite | §E15 gap list |
| TEST-05 | E2E fresh start: ten tickers stream, $10,000 | §D11: use `toHaveText("$10,000.00")` and `main-chart` `data-points` growth |
| TEST-06 | E2E watchlist add/remove; buy and sell update cash, positions, heatmap, P&L | §D11: fix the P&L assertion, add sell-side heatmap and P&L checks, remove the blank Sell click |
| TEST-07 | E2E held ticker keeps streaming after removal; reset restores state | §D11: draft mostly valid; harden the cash read and the 10-row check |
| TEST-08 | E2E mocked chat: response and inline trade | §D11: draft valid; add an assistant-text assertion |
| TEST-09 | E2E SSE reconnection after drop; missing-token case with `LLM_MOCK=false` and no `ANTHROPIC_*` | §D10, §D12: second service on 8002 plus a `nokey` project; fulfill-then-block route technique |
</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Build static frontend | Build stage (Node 22) | - | `next build` with `output: "export"` (next.config.ts:13) |
| Serve API, SSE, static files | API / Backend (uvicorn, one worker) | - | `mount_frontend` serves `STATIC_DIR` (frontend.py:19-48); price cache is in memory, so one process only |
| Persist SQLite | Database / Storage (named volume `/app/db`) | - | `DB_PATH=/app/db/finally.db`; `Database.__init__` mkdirs the parent (database.py:35) |
| Secrets/config | Host `.env` -> `podman run --env-file` | Backend env readers | `.env` is excluded from the image (.containerignore:2); config.py loads `/.env` in the container, which does not exist |
| Host port forwarding (Windows) | Podman WSL machine (`wslrelay`) | Windows (portproxy, if any) | Probed in §C8 |
| Start/stop orchestration | Host scripts (bash, PowerShell) | Podman CLI | Thin wrappers per PLAN §11 |
| E2E app lifecycle | Compose file (`test/compose.test.yml`) | compose runner | App containers only; Playwright on the host |
| E2E assertions | Browser (Playwright Chromium on host) | REST via `request` fixture | Reset via `POST /api/portfolio/reset` before each test |

## Standard Stack

### Core
| Tool / Image | Version | Purpose | Why Standard |
|--------------|---------|---------|--------------|
| `node:22-slim` | resolves to Node 22.23.5 today | Frontend build stage | PLAN pins Node 22 LTS. `[VERIFIED: podman image inspect, NODE_VERSION=22.23.5; Docker Hub tag 22-slim -> 200]` |
| `python:3.12-slim` | resolves to 3.12.16 today | Runtime stage | PLAN pins 3.12. `[VERIFIED: podman image inspect, PYTHON_VERSION=3.12.16; Docker Hub tag -> 200]` |
| `ghcr.io/astral-sh/uv:0.13.9` | 0.13.9 | uv binary copied into the runtime | Current `latest` carries `org.opencontainers.image.version: 0.13.9`; tag `0.13.9` exists. `[VERIFIED: ghcr.io manifest HEAD 200; image label]` |
| `@playwright/test` | 1.65.1 (npm `latest`) | E2E runner | Already resolved in `test/node_modules`. `[VERIFIED: npm view dist-tags latest=1.65.1; npm ls]` |
| Chromium for Playwright 1.65.1 | revision 1255 (Chrome for Testing 159.0.8154.6) | Browser | `[VERIFIED: test/node_modules/playwright-core/browsers.json; present at %LOCALAPPDATA%\ms-playwright\chromium-1255 and chromium_headless_shell-1255]` |

### Supporting
| Tool | Version | Purpose | When to Use |
|------|---------|---------|-------------|
| `podman-compose` via `uvx podman-compose@1.6.0` | 1.6.0 (PyPI, 2026-06-03) | Runs `test/compose.test.yml` | Only if the user approves (Open Question 1). `[VERIFIED: PyPI JSON version 1.6.0; GitHub containers/podman-compose release v1.6.0 2026-06-03]` `[WARNING: flagged as suspicious by the legitimacy seam (unknown-downloads, no-repository in PyPI metadata) - verify before using.]` |
| uv / uvx (host) | 0.12.9 | Runs podman-compose ephemerally | `[VERIFIED: uvx --version]` |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `uvx podman-compose` | User installs `docker-compose` v5.8.0 or `podman-compose` on PATH so `podman compose` works | Matches PLAN wording exactly, but it is a machine change. User's call. |
| `uvx podman-compose` | `podman build` + `podman run` lines in `test/package.json` scripts | No new tool. The compose file becomes documentation only and duplicates its parameters. Use this fallback if the user rejects both of the above. |
| `podman kube play` | - | Different file format (Kubernetes YAML); contradicts "compose.test.yml". Reject. |
| `uvicorn --host ::` (dual-stack) | - | Probed: `localhost` (::1) worked, but IPv4 paths (VM IP, in-VM 127.0.0.1) returned 000 in one run. Cause not isolated. Reject: unverified, and the explicit `127.0.0.1` publish already works. |

**Installation (E2E, from `test/`):**
```bash
npm ci                          # after test/package-lock.json is committed (npm install the first time)
npx playwright install chromium # no-op here: chromium-1255 already cached
```

## Package Legitimacy Audit

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| @playwright/test 1.65.1 | npm | published 2026-11-13 (10 days) | 138,786,046/wk | github.com/microsoft/playwright | [SUS] reason `too-new` | Flagged. Already installed and the only E2E dependency. Planner adds a `checkpoint:human-verify` before generating `test/package-lock.json` |
| podman-compose 1.6.0 | PyPI | published 2026-06-03 | unknown (seam) | PyPI metadata none; GitHub containers/podman-compose exists with a matching v1.6.0 release | [SUS] reasons `unknown-downloads`, `no-repository` | Flagged. Use only after user approval (Open Question 1) |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** @playwright/test, podman-compose. The planner inserts a `checkpoint:human-verify` before each install. No postinstall scripts (`npm view @playwright/test scripts.postinstall` is empty).

## Architecture Patterns

### System Architecture Diagram

```
 user shell                         Podman WSL machine (rootless)                 container "finally"
 ----------                         -----------------------------                 -------------------
 scripts/start_* --build? -->  podman build (Containerfile) --> image "finally"
                 --run-->      podman run -p 127.0.0.1:8000:8000
                               -v finally-data:/app/db --env-file .env   --> uvicorn app.main:app (PID 1, 1 worker)
                                                                               |-- lifespan: Database(/app/db/finally.db).init()
 browser http://localhost:8000                                                 |-- simulator -> PriceCache
   -> Windows 127.0.0.1:8000 (wslrelay) -> VM pasta 127.0.0.1:8000 ----------> |-- /api/* REST, /api/stream/prices SSE
                                                                               '-- /* static export (/app/static)
 scripts/stop_* --> podman rm -f finally (volume kept)

 E2E: compose runner -f test/compose.test.yml up -d --build
        service app        (LLM_MOCK=true)  127.0.0.1:8001 -> 8000   (no volume: fresh DB per up)
        service app-nokey  (LLM_MOCK=false, no ANTHROPIC_*) 127.0.0.1:8002 -> 8000
      test/: npx playwright test
        globalSetup polls /api/health on 8001 and 8002
        project "mock"  -> baseURL :8001 -> e2e/app.spec.ts
        project "nokey" -> baseURL :8002 -> e2e/nokey.spec.ts
      compose runner down
```

### Recommended Project Structure
```
Containerfile            # multi-stage (edit: uv pin, graceful-shutdown flag)
.containerignore         # add NUL, prior-impl, .gsd, .ruff_cache
.gitattributes           # NEW: *.sh text eol=lf
scripts/start_mac.sh     # 127.0.0.1 publish, .env check, podman image exists
scripts/stop_mac.sh      # unchanged
scripts/start_windows.ps1# no ErrorActionPreference Stop; image exists; $LASTEXITCODE checks
scripts/stop_windows.ps1 # unchanged
test/compose.test.yml    # two services, one image, 127.0.0.1:8001/8002, dockerfile: Containerfile
test/playwright.config.ts# projects mock/nokey, globalSetup, expect timeout
test/global-setup.ts     # NEW: wait for both /api/health
test/e2e/app.spec.ts     # fixed and extended
test/e2e/nokey.spec.ts   # NEW: missing-token scenario
test/package.json        # scripts e2e:up / e2e:down / test
test/package-lock.json   # NEW, committed
```

### Pattern 1: Containerfile (recommended final form)
**What:** The draft plus three small changes. Every line other than the uv tag and the CMD flag was verified working.
```dockerfile
# Source: draft Containerfile (verified), uv tag verified on ghcr.io
FROM node:22-slim AS frontend
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.13.9 /uv /usr/local/bin/uv
WORKDIR /app
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY backend/app ./app
COPY --from=frontend /build/out ./static
ENV STATIC_DIR=/app/static DB_PATH=/app/db/finally.db PATH="/app/.venv/bin:$PATH"
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--timeout-graceful-shutdown", "3"]
```
Evidence for each step:
- **Layer order and cache:** the dependency manifests are copied before the sources in both stages, so `npm ci` and `uv sync` are cached until a lockfile changes.
- **`uv sync --frozen --no-dev --no-install-project`:** run in a temp dir containing only `pyproject.toml` and `uv.lock`, with no README, it exits 0 and installs fastapi 0.128.7, uvicorn 0.40.0 and the rest. `--no-install-project` skips the hatchling build, so `readme = "README.md"` and `packages = ["app"]` are never evaluated. `[VERIFIED: throwaway run this session]`
  - `--no-dev` is a no-op: dev tools are an `[project.optional-dependencies] dev` extra (pyproject.toml:16-24), and extras are not installed unless requested. It is harmless; keep it.
  - `uv.lock` header is `version = 1` / `revision = 3`. `uv lock --check` reports "Resolved 48 packages".
- **Runtime import:** `WORKDIR /app` plus `uvicorn app.main:app` imports `/app/app/main.py`. The existing stale image logs `Application startup complete` with the same layout. `[VERIFIED: probe container logs]`
- **Non-.py runtime file:** `SCHEMA = (Path(__file__).parent / "schema.sql").read_text()` (database.py:12), and the file is `backend/app/db/schema.sql`, so `COPY backend/app` includes it. `backend/db/` holds only `__pycache__` and is not needed. `[VERIFIED: find app -type f; database.py:12]`
- **Static export:** next.config.ts:3 `const dev = process.env.NODE_ENV === "development";`, with rewrites only under `dev` and `{ output: "export" }` otherwise (lines 8-13). `next build` produced `frontend/out/index.html` (1.4 MB total) in 20 s. `[VERIFIED: local build]`
- **Native Linux binaries:** `npm ci` on Linux gets them from the lockfile: `node_modules/@next/swc-linux-x64-gnu` (package-lock.json:1310), `@tailwindcss/oxide-linux-x64-gnu` (:1989), `lightningcss-linux-x64-gnu` (:6145), and arm64 variants (:1272). `npm ci --dry-run` passes, so the lock is in sync.
- **`.env` stays out of the image:** config.py:8 `ROOT = Path(__file__).resolve().parents[2]` resolves to `/` in the container (`/app/app/config.py`). `load_dotenv(ROOT / ".env")` therefore looks for `/.env`, which does not exist, and `.containerignore` excludes `.env` anyway.
- **`--timeout-graceful-shutdown 3`:** see Pitfall 3.

### Pattern 2: Start script (bash)
```bash
#!/usr/bin/env bash
# Build (if needed) and run FinAlly. Flags: --build (force rebuild), --open (open browser).
set -euo pipefail
cd "$(dirname "$0")/.."

BUILD=0; OPEN=0
for arg in "$@"; do
  case "$arg" in --build) BUILD=1 ;; --open) OPEN=1 ;; esac
done

[ -f .env ] || { echo "Missing .env: copy .env.example to .env first" >&2; exit 1; }
if [ "$BUILD" = 1 ] || ! podman image exists finally; then
  podman build -t finally .
fi

podman rm -f finally >/dev/null 2>&1 || true
podman run -d --name finally -p 127.0.0.1:8000:8000 -v finally-data:/app/db --env-file .env finally >/dev/null
echo "FinAlly is running at http://localhost:8000"
if [ "$OPEN" = 1 ]; then (open http://localhost:8000 || xdg-open http://localhost:8000) >/dev/null 2>&1 || true; fi
```

### Pattern 3: Start script (PowerShell, works in 5.1 and 7)
```powershell
# Build (if needed) and run FinAlly. Flags: -Build (force rebuild), -Open (open browser).
param([switch]$Build, [switch]$Open)
Set-Location (Join-Path $PSScriptRoot "..")

if (-not (Test-Path .env)) { Write-Host "Missing .env: copy .env.example to .env first"; exit 1 }
podman image exists finally
if ($Build -or $LASTEXITCODE -ne 0) {
  podman build -t finally .
  if ($LASTEXITCODE -ne 0) { exit 1 }
}

podman rm -f finally *> $null
podman run -d --name finally -p 127.0.0.1:8000:8000 -v finally-data:/app/db --env-file .env finally | Out-Null
if ($LASTEXITCODE -ne 0) { exit 1 }
Write-Host "FinAlly is running at http://localhost:8000"
if ($Open) { Start-Process "http://localhost:8000" }
```
Do not use `$ErrorActionPreference = "Stop"` (see Pitfall 1). `podman image exists` writes nothing and returns 1 or 0. `[VERIFIED: PS 5.1 and pwsh 7: "exists-missing: LASTEXITCODE=1", "exists-present: LASTEXITCODE=0"]`

### Pattern 4: compose file (two services, one image)
```yaml
# E2E app containers, built from one image. From the repo root:
#   <runner> -f test/compose.test.yml up -d --build   (runner: see README)
name: finally-e2e
services:
  app:
    build: { context: .., dockerfile: Containerfile }
    image: localhost/finally-e2e:latest
    ports: ["127.0.0.1:8001:8000"]
    environment:
      LLM_MOCK: "true"
  app-nokey:
    build: { context: .., dockerfile: Containerfile }
    image: localhost/finally-e2e:latest
    ports: ["127.0.0.1:8002:8000"]
    environment:
      LLM_MOCK: "false"
```
- **No volume:** each `down` then `up` starts from a fresh, seeded DB inside the container layer.
- **No `env_file`, no pass-through `environment` entries:** `app-nokey` sees no `ANTHROPIC_*` variables.
- **The second build is fully layer-cached.** Duplicating the build block avoids depending on YAML anchors or `x-` keys.
- **`dockerfile: Containerfile` is kept for other compose providers.**
  - podman-compose finds `Containerfile` on its own: its lookup list is `"Containerfile", "ContainerFile", "containerfile", "Dockerfile", ...` (podman_compose.py:3784-3786 on main). `[VERIFIED: source]`
  - docker compose only looks for `Dockerfile`. `[ASSUMED]`
- **`.containerignore` is honoured** because podman-compose shells out to `podman build`, and that "only uses .containerignore" when both files exist. `[CITED: docs.podman.io podman-build]`
- **Host ports 8001 and 8002** avoid both the running app on 8000 and the portproxy. Both are free. `[VERIFIED: netstat]`
- **The project `name`** comes from the top-level `name:` (podman_compose.py:2958, `project_name = content.get("name")`).

### Pattern 5: Playwright config with two projects
```ts
import { defineConfig } from "@playwright/test";

/** E2E against the compose containers: mock LLM on 8001, no-token instance on 8002. */
export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  timeout: 30_000,
  expect: { timeout: 10_000 },
  globalSetup: "./global-setup.ts",
  projects: [
    { name: "mock", testIgnore: /nokey\.spec\.ts/, use: { baseURL: process.env.BASE_URL ?? "http://localhost:8001" } },
    { name: "nokey", testMatch: /nokey\.spec\.ts/, use: { baseURL: process.env.NOKEY_URL ?? "http://localhost:8002" } },
  ],
});
```
`global-setup.ts` polls `GET {url}/api/health` for both URLs, once a second for up to 90 s, and throws if either never answers. Probe containers took 4-25 s to become reachable. Node `fetch("http://localhost:...")` reaches a `127.0.0.1` listener. `[VERIFIED: node probe]`

### Anti-Patterns to Avoid
- **`-p 8000:8000` without a host IP on Windows:** `localhost` hangs or resets (§C8). It also exposes an unauthenticated trading app on all interfaces.
- **`$ErrorActionPreference = "Stop"` around native commands in PS 5.1:** stderr kills the script.
- **Asserting a value read once (`innerText()` then `expect(...).toBe`):** no auto-retry. Use web-first assertions (`toHaveText`, `expect.poll`).
- **Asserting the transient `connected` state in the drop step, or the heat colour sign right after a buy:** P&L sits at about 0 and flips sign tick to tick.
- **Relying on `route.abort()` or `context.setOffline(true)` to drop an already-open EventSource:** neither affects an established stream. `[VERIFIED: probe, message count kept rising while offline]`

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Multi-container test lifecycle | Custom node script that parses compose YAML | A compose runner (podman-compose) or plain `podman run` lines | Compose is the PLAN contract |
| Waiting for readiness | Fixed `sleep` | Poll `/api/health` (globalSetup) | Startup took 4-25 s in probes |
| Image existence check | Parsing `podman images` output | `podman image exists` | Quiet, exit code only, works in PS 5.1 |
| Python env in image | pip / requirements.txt | `uv sync --frozen` | Lockfile reproducibility; user rule |
| Browser install | Manual download | `npx playwright install chromium` | Revision-matched (1255) |

## Runtime State Inventory

Not a rename phase, but runtime state matters here:

| Category | Items Found | Action Required |
|----------|-------------|-----------------|
| Stored data | Volume `finally-data`, created 2026-11-14 17:31 CET, before Phase 1's schema change on 2026-11-18 (`6d205c5`, user_id on users_profile). Contents unknown; not inspected, per constraints. | First start with `-Build`, then `GET /api/portfolio`. A 500 points to an old schema: ask the user before `podman volume rm finally-data` (destructive). |
| Live service config | Windows portproxy `127.0.0.1:8000 -> 172.24.236.194:8000` (not ours) | User decision (Open Question 2) |
| OS-registered state | None for FinAlly. Exited containers `pm-app` and `prelegal` publish 8000 but hold no port while exited (probe-2 bound 8000 fine). | None |
| Secrets/env vars | `.env` exists (not read). `.env.example` has 6 vars. | None; README tells users not to quote values |
| Build artifacts | `localhost/finally:latest` built 2026-11-18 15:16 UTC (stale code; predates Phases 5-6). The start script only builds when the image is absent. | First run must use `--build` / `-Build`; the plan's verification does so |

## Common Pitfalls

### Pitfall 1: PowerShell 5.1 turns redirected native stderr into a terminating error
**What goes wrong:** `start_windows.ps1` aborts at `podman image inspect finally *> $null` when the image is absent, so the build-when-absent path never runs.
**Evidence:** script-shaped probe with no try block:
- PS 5.1: `podman : Error: unable to inspect "nonexistent-zz-script" ... FullyQualifiedErrorId : NativeCommandError`, `exit=1`.
- pwsh 7.7: `missing branch reached / script continued`, `exit=0`.
- Even a successful command (`cmd /c "echo x 1>&2"`, exit 0) throws in PS 5.1 when it is redirected with `*> $null` under `Stop`.
- Without redirection, neither shell throws, and `$PSNativeCommandUseErrorActionPreference` is `False` in pwsh 7.7.
**How to avoid:** Drop `$ErrorActionPreference = "Stop"`, use `podman image exists`, and check `$LASTEXITCODE` after `build` and `run`.
**Warning signs:** The script exits with a red `NativeCommandError` and no build output.

### Pitfall 2: A failed `podman run` still prints "running"
**What goes wrong:** With no `.env`, `podman run --env-file` prints `Error: parsing file "...": open ...: The system cannot find the path specified.` and exits **125**. The PowerShell script then printed "script printed success line" (exit 0) in PS 5.1. The bash draft is safe because of `set -e`.
**How to avoid:** Check for `.env` up front and check `$LASTEXITCODE` after `podman run`.

### Pitfall 3: `podman stop`/`rm -f` waits the full timeout while a browser tab holds the SSE stream
**Evidence:**
- With no clients, `podman stop` takes 0 s and the logs show a clean `Shutting down ... Application shutdown complete`.
- With one live SSE client (15 KB received), `podman stop -t 15` took **15 s**, then SIGKILL.
- `podman rm -f` waits 10 s by default ("Seconds to wait before forcibly stopping the container"). `[CITED: docs.podman.io podman-rm]`

**Cause:** uvicorn waits for open connections, and the SSE generator only exits on client disconnect (stream.py loop `while not await request.is_disconnected()`).
**How to avoid:** Add the CMD flag `--timeout-graceful-shutdown 3`; the option exists in uvicorn 0.40.0 (uvicorn/main.py:284). That uvicorn cancels the streams after the timeout and still runs the lifespan shutdown is `[ASSUMED]`; verify with a timed `podman stop` while a tab is open.
**Data safety:** Committed SQLite WAL data survives a SIGKILL anyway. `[ASSUMED]`

### Pitfall 4: `.env` parsing by `--env-file` differs from python-dotenv
**Evidence:** throwaway file in the stale image:
| Line in file | Resulting variable |
|--------------|--------------------|
| `A_EMPTY=` | `''` (set to empty, not unset) |
| `A_QUOTED="quoted value"` | `'"quoted value"'` (quotes kept) |
| `A_SINGLE='single'` | `"'single'"` (quotes kept) |
| `A_SPACE = spaced` | key `'A_SPACE '` (trailing space in the name) |
| `A_CRLF=crlf\r\n` | `'crlf'` (CR stripped) |
| `A_HASH=val # trailing` | `'val # trailing'` |
| `# comment` | ignored |
| UTF-8 BOM at file start | becomes part of the first key (`'\ufeffA_BOM'`) |

**Backend impact:**
- An empty `MASSIVE_API_KEY` selects the simulator (factory.py:41, `os.environ.get("MASSIVE_API_KEY", "").strip()`).
- An empty `ANTHROPIC_*` value counts as missing (client.py:51, `if not os.environ.get(name)`).
- A quoted token reaches the gateway with its quotes and fails with 401 ("AI gateway rejected the token"). Local runs use python-dotenv, which strips quotes, so the two paths disagree.
- `.env.example` starts with a comment line, so a BOM would land harmlessly on that comment.

**How to avoid:** The README says to create `.env` by copying `.env.example` and to write values without quotes or spaces around `=`.

### Pitfall 5: The `NUL` file at the repo root inside the build context
**What goes wrong:** On Windows, `NUL` is a reserved device name, and a stray `NUL` file at the repo root can break a context upload. The file was created 2026-11-18 16:17, one minute after the stale image's build time (15:16 UTC = 16:16 CET), so it may or may not have been in that build. Not tested. `[ASSUMED risk]`
**How to avoid:** Add `NUL` to `.containerignore`. Also add `prior-impl`, `.gsd`, `.ruff_cache` and `**/.pytest_cache` to shrink the context. Never stage `NUL`.

### Pitfall 6: The stale image gets reused
The start script only builds when the image is absent, and `localhost/finally:latest` exists with pre-Phase-5 code. The first run must use `--build` / `-Build`; the plan verification and README say so.

### Pitfall 7: Shell scripts lose LF or the exec bit
**Evidence:**
- No `.gitattributes`.
- `core.autocrlf=true` (system gitconfig); `core.filemode=false`.
- The scripts are untracked, LF in the working tree (`od -c` shows `\n`), and `file` reports them as executable.

With `filemode=false`, new files are committed as 100644. **How to avoid:** Add `.gitattributes` with `*.sh text eol=lf`. The orchestrator stages with `git add --chmod=+x scripts/start_mac.sh scripts/stop_mac.sh`, or runs `git update-index --chmod=+x` on them after adding, then checks with `git ls-files --stage scripts/*.sh` (expect `100755`).

## Code Examples

### SSE drop and reconnect (verified technique for this implementation)
```ts
// Source: probe against the built frontend/out this session (reconnecting at 15 ms, reconnect 525 ms / 1093 ms)
test("SSE reconnects after the connection drops", async ({ page }) => {
  let calls = 0;
  let blocked = true;
  await page.route("**/api/stream/prices", (route) => {
    calls += 1;
    if (calls === 1) {
      // One event, then the server closes the stream: a dropped connection.
      return route.fulfill({ status: 200, contentType: "text/event-stream",
        body: 'retry: 500\n\ndata: {"prices": {}, "market_closed": false}\n\n' });
    }
    return blocked ? route.abort() : route.fallback();
  });
  await page.reload();
  const dot = page.getByTestId("status-dot");
  await expect(dot).not.toHaveAttribute("title", "connected");
  await expect(dot).toHaveAttribute("title", "disconnected", { timeout: 10_000 }); // DOWN_AFTER_MS 5000
  blocked = false;
  await expect(dot).toHaveAttribute("title", "connected", { timeout: 15_000 });
  const before = Number(await page.getByTestId("main-chart").getAttribute("data-points"));
  await expect.poll(async () => Number(await page.getByTestId("main-chart").getAttribute("data-points")))
    .toBeGreaterThan(before);
});
```
**UI behaviour** (usePrices.ts):
- Initial status is `"reconnecting"` (line 38).
- `onopen` sets `connected`.
- An error while the browser retries sets `reconnecting`, and a single 5000 ms timer (`DOWN_AFTER_MS`, line 8) moves it to `disconnected`.
- An error with `readyState === CLOSED` sets `disconnected` and reopens after 2000 ms (`REOPEN_MS`, line 9).

**Display:** `title` is the status string and the colours are `bg-up`, `bg-accent` and `bg-down` (Header.tsx:4-8, 45).

**Retry timing:** the server sends `retry: 1000` (stream.py `RETRY_MS = 1000`).

**Probe results:**
- Reload with abort: `reconnecting` at 5 ms, `disconnected` at 5039 ms, `connected` 1093 ms after unroute.
- Finite body then continue: `reconnecting` at 15 ms, `connected` at 525 ms.

### Missing-token spec (project `nokey`, base URL :8002)
```ts
test("missing token: chat shows an error and the rest of the app works", async ({ page, request }) => {
  await request.post("/api/portfolio/reset");
  await page.goto("/");
  await expect(page.getByTestId("cash")).toHaveText("$10,000.00");
  await page.getByLabel("chat message").fill("hello");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByTestId("chat-error")).toContainText("missing ANTHROPIC_AUTH_TOKEN");
  await expect(page.getByTestId("watch-AAPL")).toContainText("$");
  await page.getByLabel("trade ticker").fill("AAPL");
  await page.getByLabel("trade quantity").fill("1");
  await page.getByRole("button", { name: "Buy" }).click();
  await expect(page.getByTestId("pos-AAPL")).toBeVisible();
});
```
**Backend text:** `f"AI chat is not configured: missing {', '.join(missing)}"` with code `chat_unavailable` (client.py:53-55), and `"chat_unavailable": 503` (errors.py:22).

**Frontend text:** `errorMessage` falls through to `body.detail` for 503 (api.ts:23, `return body.detail ?? body.error ?? \`HTTP ${status}\`;`), shown in `data-testid="chat-error"` `role="alert"` (ChatPanel.tsx:171).

## D11: Audit of `test/e2e/app.spec.ts` against the real code

| Spec line | Locator / assertion | Exists? | Evidence (file:line, verbatim) | Fix |
|-----------|--------------------|---------|-------------------------------|-----|
| 9 | `getByTestId("status-dot")` title `"connected"` | yes | Header.tsx:45 `data-testid="status-dot" title={props.status}`; usePrices.ts:6 `"connected" \| "reconnecting" \| "disconnected"` | ok |
| 7 | `request.post("/api/portfolio/reset")` | yes | portfolio.py routes:41-46 `@router.post("/reset")`; reset.py:12 `CLEARED = ("positions", "trades", "portfolio_snapshots", "chat_messages", "watchlist")` | Assert `.ok()` |
| 13-14 | `getByLabel("trade ticker")`, `"trade quantity"` | yes | TradeBar.tsx:51 `aria-label="trade ticker"`, :57 `aria-label="trade quantity"` | ok |
| 15, 38, 42 | button `Buy` / `Sell` | yes, unique | TradeBar.tsx:67-76; no other button text contains Buy or Sell | ok |
| 20 | `watch-${t}` | yes | Watchlist.tsx:41 ``data-testid={`watch-${props.ticker}`}`` | ok |
| 22, 37, 87 | `money(page,"cash")` reads `innerText` once | testid yes; **race** | Header.tsx:31 `data-testid="cash"`; shows `"--"` until the portfolio loads (Header.tsx:10) -> `Number("--")` is NaN, with no retry | Use `await expect(page.getByTestId("cash")).toHaveText("$10,000.00")`, and `expect.poll(() => money(...))` for less-than or greater-than |
| 23 | `watch-AAPL` contains `$` | yes | Watchlist.tsx:54 `{price ? money(price.price) : "--"}` | Keep. **Streaming is not proven**: add a poll that `main-chart` `data-points` grows (MainChart.tsx:20 `data-testid="main-chart" data-points={points.length}`; every SSE message appends, usePrices.ts:74-79) and a check that all 10 rows contain `$` |
| 27-28 | `getByLabel("add ticker")`, button `Add` | yes | Watchlist.tsx:150 `aria-label="add ticker"`, :159-164 button `Add` (disabled until text) | ok |
| 30 | `getByLabel("remove PYPL")` | yes | Watchlist.tsx:64 ``aria-label={`remove ${props.ticker}`}`` | ok |
| 36 | `pos-AAPL` | yes | PositionsTable.tsx:49 ``data-testid={`pos-${r.ticker}`}`` | ok |
| 38 | **early `Sell` click on a blank form** | flaw | TradeBar.tsx:33 sends `ticker.trim().toUpperCase() \|\| selected` and `Number(quantity)`, which is `Number("")` = 0 -> 400 `invalid_quantity` "quantity must be a finite number greater than 0" (tickers.py:26) | Delete lines 38-39 |
| 43 | `pos-AAPL` count 0 after a full sell | yes | services/portfolio.py:98-99 `if remaining == 0:` / `DELETE FROM positions WHERE id = ?` | ok. **Add:** cash increases after the sell (poll), `heat-AAPL` count 0, `pnl-chart` `data-points` increases after the sell |
| 48 | `trade-message` contains `cash` | yes | TradeBar.tsx:78 `data-testid="trade-message"`; detail `f"buying {quantity} {ticker} costs ${cost:.2f}, cash is ${cash:.2f}"` (services/portfolio.py:65-67); api.ts:20 passes the detail for 400 | ok (extra scenario, keep) |
| 53-55 | `heat-MSFT` visible; `data-fill` matches green or red | yes | Heatmap.tsx:25 ``<g data-testid={`heat-${name}`} data-fill={fill}>``; portfolio.ts:29-31 `` `rgba(63,185,80,${alpha})` `` / `` `rgba(248,81,73,${alpha})` ``. Real render: `MSFT rgba(63,185,80,0.41)`, `AAPL rgba(248,81,73,0.4)`; visible at 1280x720 | ok. Keep the either-colour regex: right after a buy P&L is about 0 and the sign flips per tick. Colour correctness is covered by frontend unit tests |
| 56-58 | `pnl-chart` `data-points` > 1 | **broken** | PnlChart.tsx:20 `data-points={data.length}`; reset clears `portfolio_snapshots` (reset.py:12); a trade adds exactly one (services/portfolio.py:53 `insert_snapshot(conn, cache)`); the loop adds one every 30 s (snapshots.py:10 `INTERVAL_SECONDS = 30`) -> after one buy the count is 1, so `> 1` waits for the loop and fails at the 5 s default expect timeout (the draft sets none) | Read the count before the trade, assert `toBeGreaterThan(before)` after the buy, and again after the sell |
| 62-63 | `getByLabel("chat message")`, button `Send` | yes | ChatPanel.tsx:183 `aria-label="chat message"`, :194-199 `Send` | ok |
| 64 | `chat-action` contains `Executed: buy 1 AAPL` | yes | ChatPanel.tsx:30 `data-testid="chat-action"`, :33 `{l.ok ? "Executed" : "Failed"}: {l.text}`, :15 `` `${t.side} ${t.quantity} ${t.ticker}` ``; mock.py:18-20 `if "buy" in text.lower():` -> `TradeIn(ticker="AAPL", side="buy", quantity=1)`, message `"Buying 1 AAPL for you."` | ok. Add `getByTestId("chat-assistant").last()` contains `Buying 1 AAPL for you.` (ChatPanel.tsx:149 ``data-testid={`chat-${m.role}`}``) |
| 66-68 | `add PYPL` -> `watch-PYPL` | yes | mock.py:13 `ADD_RE = re.compile(r"\badd\s+([A-Z][A-Z.\-]{0,4})\b", re.IGNORECASE \| re.ASCII)` | ok |
| 72-78 | held NVDA removed from the watchlist; `pos-NVDA` text changes; API positions length 1 | yes | Portfolio response key `positions` (types.ts:28 `positions: Position[];`) | ok. Price changes are random (2-decimal rounding, simulator.py:117 `round(self._prices[ticker], 2)`), so give the poll an explicit `timeout: 15_000` |
| 84 | button `Reset portfolio` | yes | Header.tsx:37-43 | ok |
| 85-87 | after reset: pos gone, `watch-MSFT` back, cash 10000 | yes | page.tsx:94-98 reset -> refresh | Use `toHaveText("$10,000.00")`; add `locator('[data-testid^="watch-"]')` `toHaveCount(10)` |
| 91-97 | SSE route abort + reload, then unroute | **weak** | Initial status is already `"reconnecting"` (usePrices.ts:38), so line 93 passes with no drop at all | Replace with the fulfill-then-block test above |
| - | Missing-token scenario | **missing** | - | Add `e2e/nokey.spec.ts` + `nokey` project |

**Other flake notes:**
- `workers: 1` is required, because all tests share one DB and reset it. Keep it.
- Expect timeout 10 s; container latency is low, but the history refresh is on a 30 s timer (page.tsx:50).
- The default viewport (1280x720) renders the heatmap and P&L panel (`pnl-chart` box 280x146 at 1280x720). `[VERIFIED: probe]`

**Scenario coverage after the fixes:**
| Scenario | Test |
|----------|------|
| fresh start | test 1 |
| watchlist add/remove | test 2 |
| buy and sell with heatmap and P&L | tests 3 + 5, merged or extended |
| held ticker | test 7 |
| reset | test 8 |
| mocked chat | test 6 |
| SSE drop | test 9, rewritten |
| missing token | `nokey.spec.ts` |

## Answers to the brief, questions A-F (concise, with evidence)

**A2 Pins.**
- Keep `node:22-slim` and `python:3.12-slim`; major.minor tags meet PLAN's "pinned Node 22 / Python 3.12".
- Change `ghcr.io/astral-sh/uv:latest` to `ghcr.io/astral-sh/uv:0.13.9`, the current release, which equals today's `latest`. The local uv 0.12.9 reads the same lock format (`version = 1`, `revision = 3`).
- Digest pinning is overkill here.

**A3 Memory.**
- The Podman machine setting is 2048 MB, but inside the VM `free -m` shows `Mem: 15843` total and 13217 MB available. The 2 GiB setting does not appear to cap the VM, and the build fits either way (1.1 GB peak). Why the VM sees 15.8 GB is not established; the WSL-shared-VM explanation is `[ASSUMED]`. `[VERIFIED: podman machine ssh free -m]`
- The local `next build` peaked at about 1097 MB of node working set and took 20 s.
- The image build fits. Its total time (npm ci + build + uv sync) is unmeasured, roughly 2-5 min on the first build. `[ASSUMED]`

**A4 Runtime.**
- **User:** keep root. Rootless Podman already maps container root to the host user (`"Rootful": false`). The existing `finally-data` volume was written by container root, and switching to `USER` would need chown work for no gain.
- **PID 1:** uvicorn as PID 1 in exec-form CMD handles SIGTERM (0 s stop with no clients).
- **HEALTHCHECK:** skip it. Podman's default build format is OCI ("oci (OCI image-spec v1.0, the default)") `[CITED: docs.podman.io podman-build]`, which has no healthcheck field `[ASSUMED]`. Readiness is handled by globalSetup polling.

**B5 Scripts audit.**
| Item | `start_mac.sh` | `start_windows.ps1` | `stop_mac.sh` | `stop_windows.ps1` |
|------|---------------|---------------------|---------------|---------------------|
| Syntax | `bash -n` OK | AST parse 0 errors (5.1, 7) | `bash -n` OK | AST parse 0 errors |
| Build when absent | OK | **broken on 5.1** (Pitfall 1) | - | - |
| `--build` / `-Build` | OK | OK in 7 | - | - |
| Idempotent (`rm -f` then `run`) | OK | OK | OK (`rm -f` on missing exits 0, no stderr) | OK |
| Missing `.env` | exits via `set -e` with the raw podman error | **prints success** | - | - |
| URL line / `--open` | OK | OK (`Start-Process`) | - | - |
| Volume kept | yes (no `volume rm`) | yes | yes | yes |
| Publish | change to `127.0.0.1:8000:8000` | same | - | - |

`Set-Location` in the PS script leaves the caller in the repo root; this was verified and is harmless. Execution policy is `RemoteSigned` in pwsh 7, so local scripts run. The README fallback is `powershell -ExecutionPolicy Bypass -File scripts\start_windows.ps1`.

**B6.** No `.gitattributes`; `core.autocrlf=true`; `core.filemode=false`. See Pitfall 7.

**B7.** See Pitfall 4.

**C8 Windows localhost (exact observations).**
- Machine: `"UserModeNetworking": false`, `"Rootful": false`; VM `eth0` is `172.24.236.194/20`.
- `netsh interface portproxy show all`: `127.0.0.1  8000  172.24.236.194  8000`.
- `Get-NetTCPConnection -LocalPort 8000`: `127.0.0.1 8000 Listen 4836` (svchost).
- Default publish `-p 18080:8000`:
  - Windows listener `[::1]:18080 LISTENING 24840`, which is `C:\Program Files\WSL\wslrelay.exe`.
  - `localhost`, `127.0.0.1` and `[::1]` all return `000`. curl -v shows `Connected to localhost (::1)`, then an empty reply.
  - PowerShell: "The underlying connection was closed".
  - Chromium: `ERR_CONNECTION_REFUSED` / `ERR_EMPTY_RESPONSE`.
  - Only the VM IP returns 200. In-VM `127.0.0.1` returns 200; in-VM `[::1]` returns 000, because uvicorn binds IPv4 only.
- Default publish on 8000: `127.0.0.1:8000` returns 200 **only through the foreign portproxy**; `localhost:8000` fails (`::1` is tried first; `Resolve-DnsName localhost` lists AAAA `::1` before A `127.0.0.1`).
- Explicit `-p 127.0.0.1:18080:8000`: Windows listener `127.0.0.1:18080 LISTENING 24840` (wslrelay). curl `localhost` 200, Chromium `localhost:18080/` 200, pwsh `localhost` 200. **This is the fix.**
- Explicit `-p 127.0.0.1:8000:8000` on this machine: wslrelay cannot bind (svchost owns `127.0.0.1:8000`), so `localhost` and `127.0.0.1` both return 000.

**Why the rule exists:** not established. Its target equals the current VM IP (172.24.236.194), so it works while that IP holds. Likely an earlier manual workaround or another tool, but the origin was not checked. The VM IP changes when WSL restarts, and the rule then goes stale. `[ASSUMED]`

**E2E impact:** using 8001/8002 with the `127.0.0.1` publish sidesteps the rule entirely.

**Resolution for criterion 1 on this machine (user decision):**
- **(a)** The user deletes the rule from an admin shell: `netsh interface portproxy delete v4tov4 listenport=8000 listenaddress=127.0.0.1`. The `127.0.0.1` publish then makes `http://localhost:8000` work.
- **(b)** The user keeps the rule. The README documents `http://127.0.0.1:8000`, but that only works through the rule with the default publish, and it conflicts with the `127.0.0.1` publish. **Recommend (a).**

**README Windows note:** "If http://localhost:8000 does not answer, run `netsh interface portproxy show v4tov4`; an old rule on port 8000 blocks Podman's forwarder. Remove it from an admin shell."

**D9.** Recommend `uvx podman-compose@1.6.0 -f test/compose.test.yml ...` behind `test/package.json` scripts (`e2e:up` = `down` then `up -d --build`; `e2e:down`). This **needs a user decision**: it fetches a PyPI tool into the uv cache, which is not a global install and not a backend dependency, but the seam rates it SUS.
- If the user rejects it, either they install a provider themselves so `podman compose` works (machine change), or the planner uses plain `podman build -t localhost/finally-e2e -f Containerfile .` plus two `podman run -d --rm --name finally-e2e-<n> -p 127.0.0.1:800N:8000 -e LLM_MOCK=...` lines.
- Each `up` gives a fresh DB (no volume); always run `down` before `up`.

**D10.** Two services, one image, two Playwright projects (Patterns 4, 5).

**D13 Playwright.**
- `^1.65.1` resolves to 1.65.1, which is `latest` (`next` is 1.66.0-alpha).
- It needs chromium 1255, which is cached (`--dry-run` shows the install location `chromium-1255`).
- README command: `cd test && npm ci && npx playwright install chromium`.
- Generate and commit `test/package-lock.json` with `npm install` in `test/`.
- Stop tracking test artefacts:
  - 62 tracked files under `test/node_modules` (63 tracked under `test/` in total); `git check-ignore` shows `test/node_modules` is not ignored.
  - Add a root `.gitignore` rule `node_modules/`.
  - The plan's commit step runs `git rm -r --cached test/node_modules test/test-results/.last-run.json` (explicit paths). `test/test-results/` is already ignored at .gitignore:213.
  - The orchestrator executes these steps, not the executor.

**D14 Persistence proof.**
A verification task runs these steps on the host. On this machine they need decision (a), or the VM-IP or 127.0.0.1 URL as appropriate.
1. `start -Build`.
2. `curl -s -X POST localhost:8000/api/portfolio/trade -H "Content-Type: application/json" -d '{"ticker":"AAPL","quantity":1,"side":"buy"}'`.
3. Record `GET /api/portfolio`, keeping `cash_balance` and `positions`.
4. Run the stop script twice; both exit 0.
5. Confirm `podman volume ls` still lists `finally-data`.
6. Start again with no `-Build`.
7. Poll `/api/health`.
8. `GET /api/portfolio` returns the same cash and position quantity.

Do not assume $10,000: the volume holds old data. A Playwright test for this is not worth it, because it would stop and start the production container from inside the suite.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `uv:latest` | Pinned `uv:0.13.9` | Now | Reproducible builds |
| Playwright `route.abort` to "drop" SSE | Fulfill a finite stream, then block, then fall back | - | Real drop semantics; abort/offline do not affect open EventSources (probed) |
| `podman compose` with an implicit provider | Explicit runner (`uvx podman-compose`) | Podman 5 has no built-in provider (verified error on this machine) | Documented command |

**Deprecated/outdated:**
- The README "Status" lines ("9 E2E tests pass", "live LLM path is untested: key expired") are stale. STATE.md records that the real gateway path ran in 06-04.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `--timeout-graceful-shutdown 3` cancels open SSE streams and still runs the lifespan shutdown | Pitfall 3 | Stop stays slow (10 s); harmless. Verify with a timed stop while a tab is open |
| A2 | The `NUL` file would break or poison the podman context upload on Windows | Pitfall 5 | None if wrong; the ignore line is cheap |
| A3 | docker compose only finds `Dockerfile` by default and honours only `.dockerignore` | Pattern 4 | Only matters for non-podman users; `dockerfile: Containerfile` covers the first point |
| A4 | podman-compose 1.6.0 works on Windows via uvx (Python shells out to `podman.exe` with Windows paths) | D9 | E2E runner fails; fall back to plain podman commands. Verify with `uvx podman-compose@1.6.0 version` |
| A5 | `-p 127.0.0.1:8000:8000` works on macOS/Linux Podman (gvproxy / pasta) | Patterns 2, 3 | macOS `localhost` fails; low risk, standard usage |
| A6 | OCI images carry no HEALTHCHECK | A4 | None; we do not use one |
| A7 | The `finally-data` volume (2026-11-14) may hold a schema incompatible with current queries | Runtime State | Start returns 500s; the user must decide whether to remove the volume |
| A8 | The portproxy rule goes stale when the WSL VM IP changes | C8 | Only affects the wording of the Windows note |
| A9 | First image build time is about 2-5 min | A3 | Planning estimate only |
| A10 | SQLite WAL keeps committed rows after SIGKILL | Pitfall 3 | Persistence proof would catch it |

## Open Questions

1. **Compose runner (USER DECISION).**
   - What we know: `podman compose` fails here ("looking up compose provider failed"). `uvx podman-compose@1.6.0` needs no global install and no backend change, but the legitimacy seam rates it SUS.
   - Recommendation: ask the user to approve `uvx podman-compose@1.6.0`. Fallbacks are a user-installed provider, or plain `podman` commands in `test/package.json`.
2. **Windows port 8000 portproxy rule (USER DECISION, machine change).**
   - What we know: the rule blocks the `127.0.0.1` publish on 8000. The fix is verified on 18080.
   - Recommendation: the user deletes the rule (admin `netsh ... delete`); then verify `curl.exe http://localhost:8000/api/health`. If the user declines, the README documents the verified 127.0.0.1/VM-IP behaviour.
3. **Existing `finally-data` volume (USER DECISION if the first start returns 500).**
   - Recommendation: run `start -Build`, then `GET /api/portfolio`. On a 500, ask before `podman volume rm finally-data`.
4. **Commit hygiene (orchestrator).** Untrack `test/node_modules` and `test/test-results/.last-run.json`, commit `.sh` files as 100755 with LF, and never stage `NUL`.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| podman | Build, run, scripts | yes | 5.8.3; machine `podman-machine-default` running, WSL, rootless, `UserModeNetworking: false` | - |
| compose provider | `test/compose.test.yml` | **no** (`podman compose` error; no podman-compose or docker-compose on PATH) | - | `uvx podman-compose@1.6.0` (user approval) or plain podman commands |
| uv / uvx | Backend, optional runner | yes | 0.12.9 | - |
| node / npm | Frontend build (host), Playwright | yes | v24.18.0 / 11.16.0 (the image uses Node 22) | - |
| Playwright + Chromium 1255 | E2E | yes | @playwright/test 1.65.1; chromium-1255 and headless-shell-1255 cached | - |
| Base images | Build | yes (local) | node:22-slim (22.23.5), python:3.12-slim (3.12.16), uv:latest (= 0.13.9; `0.13.9` tag needs a pull, likely the same digest) | - |
| VM memory | `next build` in the image | yes | VM sees 15843 MB despite the "2GiB" setting; host build peak about 1.1 GB | - |
| Host port 8000 | Start scripts, DEPLOY-06 | **conflicted** | `127.0.0.1:8000` held by svchost (portproxy) | User removes the rule (Open Question 2) |
| Host ports 8001, 8002 | E2E | yes | free (netstat) | Any free port via env |
| pwsh 7 and Windows PowerShell 5.1 | Windows scripts | yes | 7.7.0 / 5.1.26100 | - |

**Missing dependencies with no fallback:** none.
**Missing with fallback:** compose provider; a clean host port 8000 (user actions).

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | Playwright Test 1.65.1 (E2E); pytest (backend, 447 tests); Vitest (frontend, 96 tests) |
| Config file | `test/playwright.config.ts` (rewrite per Pattern 5) |
| Quick run command | `cd test && npx playwright test --list` (under 10 s, compiles specs, lists both projects) |
| Full suite command | `<runner> -f test/compose.test.yml down; <runner> -f test/compose.test.yml up -d --build; cd test && npx playwright test; <runner> ... down` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | Speed | File Exists? |
|--------|----------|-----------|-------------------|-------|-------------|
| DEPLOY-01 | Multi-stage, Node 22, Python 3.12, one worker | static + heavy | `grep -c "FROM node:22-slim\|FROM python:3.12-slim\|uv:0.13.9\|\"--workers\", \"1\"" Containerfile` (expect 4); heavy: `podman build -t finally .` then `podman image inspect finally --format '{{.Config.Cmd}}'` | fast / heavy | Containerfile exists (edit) |
| DEPLOY-02 | Volume persistence | manual-scripted | D14 steps (curl + scripts) | heavy | n/a |
| DEPLOY-03 | Start-script behaviour | static + heavy | `bash -n scripts/start_mac.sh`; `pwsh -NoProfile -Command "[void][System.Management.Automation.Language.Parser]::ParseFile((Resolve-Path scripts/start_windows.ps1),[ref]$null,[ref]$e); $e.Count"` (expect 0); `grep -c "127.0.0.1:8000:8000" scripts/start_*`; heavy: run the start script twice and get exit 0 both times; `podman ps --format '{{.Names}} {{.Ports}}'` shows `finally 127.0.0.1:8000->8000/tcp`; run with no `.env` in a temp copy (or check by reading the code) -> exit 1 | fast / heavy | scripts exist (edit) |
| DEPLOY-04 | Stop succeeds with nothing running; volume kept | heavy (cheap) | `bash scripts/stop_mac.sh; echo $?` twice -> 0; `pwsh -File scripts/stop_windows.ps1; $LASTEXITCODE`; `podman volume exists finally-data` -> 0 | under 10 s | exists |
| DEPLOY-05 | Pins + lockfiles committed | static | `git ls-files backend/uv.lock frontend/package-lock.json` (2 lines); grep pins | fast | yes |
| DEPLOY-06 | Windows localhost | manual (user) | `curl.exe -s -m 5 http://localhost:8000/api/health` -> `{"status":"ok"}` after Open Question 2 | fast once running | n/a |
| DEPLOY-07 | README content | static | `grep -n "start_windows.ps1\|portproxy\|npm run dev\|localhost:8000" README.md`; `wc -l README.md` (about 80 or fewer) | fast | yes (edit) |
| TEST-05 | Fresh start | e2e | `npx playwright test --project mock -g "fresh start"` | heavy | edit app.spec.ts |
| TEST-06 | Watchlist, buy/sell, heatmap, P&L | e2e | `npx playwright test --project mock -g "watchlist\|buy\|heatmap"` | heavy | edit |
| TEST-07 | Held ticker, reset | e2e | `npx playwright test --project mock -g "keeps its position\|reset"` | heavy | edit |
| TEST-08 | Mock chat | e2e | `npx playwright test --project mock -g "mock chat"` | heavy | edit |
| TEST-09 | SSE drop; missing token | e2e | `npx playwright test -g "SSE"`; `npx playwright test --project nokey` | heavy | SSE edit; ❌ `e2e/nokey.spec.ts` (Wave 0) |

### Sampling Rate
- **Per task commit:** the fast checks for the touched files (`bash -n`, PS AST parse, `npx playwright test --list`, grep, `npx tsc --noEmit -p test` if a tsconfig is added; it is not needed, since Playwright compiles on `--list`).
- **Per wave merge:** image build, compose up, full Playwright run (both projects), compose down.
- **Phase gate:**
  - Full E2E green.
  - D14 persistence proof.
  - Stop script run twice.
  - Windows localhost check (after the user decision).
  - Backend `uv run --extra dev pytest` (447) and frontend `npm test` (96) still green.

### Wave 0 Gaps
- [ ] `test/e2e/nokey.spec.ts`: covers TEST-09 missing token
- [ ] `test/global-setup.ts`: health wait for 8001 and 8002
- [ ] `test/package-lock.json`: generated by `npm install` (after the SUS checkpoint)
- [ ] Compose runner decision (Open Question 1) before any heavy E2E run

## Security Domain

### Applicable ASVS Categories (Level 1)
| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no (single-user, no login, by design) | - |
| V3 Session Management | no | - |
| V4 Access Control | partially | Bind the host port to `127.0.0.1` so the unauthenticated app is not reachable from the LAN (Patterns 2-4) |
| V5 Input Validation | yes (unchanged) | Existing backend validation (tickers.py, pydantic models) |
| V6 Cryptography | no | - |
| V14 Configuration | yes | `.env` excluded from the image (.containerignore:2; config.py resolves `/.env` in the container); pinned base images and uv; `npm ci` / `uv sync --frozen` from committed lockfiles; no secrets in the Containerfile or compose file |

### Known Threat Patterns
| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| App reachable from other hosts via `0.0.0.0` publish | Elevation / Tampering (anyone could trade or chat) | `-p 127.0.0.1:8000:8000` |
| Secret baked into the image | Information disclosure | `.containerignore` `.env`; `--env-file` at run time only |
| Secrets visible in `podman inspect` (env vars) | Information disclosure | Accepted for a local single-user app |
| Supply chain (floating `uv:latest`, new packages) | Tampering | Pin `uv:0.13.9`; lockfiles; SUS checkpoints for @playwright/test and podman-compose |
| Test container leaking a real token | Information disclosure | Compose services set no `env_file`; `app-nokey` has explicitly no `ANTHROPIC_*` |

## Sources

### Primary (HIGH confidence)
- Repo files read this session: Containerfile, .containerignore, scripts/*, test/*, frontend components and lib (Header, Watchlist, TradeBar, PositionsTable, Heatmap, PnlChart, MainChart, ChatPanel, usePrices, api, portfolio, pnl, format), frontend/next.config.ts, backend app/config.py, main.py, frontend.py, db/database.py, errors.py, routes/*, services/chat.py, reset.py, snapshots.py, llm/mock.py, llm/client.py, market/factory.py, market/stream.py, pyproject.toml, uv.lock header, .env.example, README.md, REQUIREMENTS.md, ROADMAP.md, STATE.md
- Probes this session:
  - Podman: machine inspect, ps, images, volumes, and throwaway `finally-probe-1..14` containers, all removed.
  - Windows networking: netsh, netstat, Get-NetTCPConnection.
  - Shell behaviour: PowerShell 5.1 and 7 error handling; `--env-file` parsing.
  - Builds and installs: local `next build`; a temp-dir `uv sync`.
  - Playwright Chromium against the built `frontend/out`, covering SSE states, heatmap `data-fill` and viewport.
- npm registry (`npm view @playwright/test`), ghcr.io manifests (uv tags), Docker Hub tag API (node, python)
- podman-compose source: https://raw.githubusercontent.com/containers/podman-compose/main/podman_compose.py (Containerfile lookup, top-level `name`)

### Secondary (MEDIUM confidence)
- https://docs.podman.io/en/latest/markdown/podman-build.1.html (.containerignore precedence, OCI default format)
- https://docs.podman.io/en/latest/markdown/podman-rm.1.html (`--time`, `--force`)
- PyPI JSON and the GitHub releases API for podman-compose 1.6.0 and docker compose v5.8.0

### Tertiary (LOW confidence)
- Training knowledge: docker compose default file names, OCI HEALTHCHECK, uvicorn graceful-shutdown cancellation (Assumptions Log)

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH (registry and local verification)
- Architecture: HIGH (draft verified; patterns probed)
- Windows networking: HIGH for observations; MEDIUM for the rule's origin
- Pitfalls: HIGH (each reproduced)
- Compose runner: MEDIUM (source-verified, not executed; needs a user decision)

**Research date:** 2026-11-23
**Valid until:** 2026-12-07 (Playwright and uv release fast; re-check `npm view @playwright/test version` and the uv tag at planning time)
