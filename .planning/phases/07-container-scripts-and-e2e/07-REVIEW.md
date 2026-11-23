---
phase: 07-container-scripts-and-e2e
reviewed: 2026-11-23T23:00:00Z
depth: standard
files_reviewed: 14
files_reviewed_list:
  - .containerignore
  - .gitattributes
  - Containerfile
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
  - README.md
findings:
  critical: 0
  warning: 4
  info: 6
  total: 10
status: issues_found
---

# Phase 7: Code Review Report

**Reviewed:** 2026-11-23T23:00:00Z
**Depth:** standard
**Files Reviewed:** 14
**Status:** issues_found

## Summary

I reviewed the Containerfile, ignore and attribute files, the four start and stop scripts, the E2E container runner, the Playwright config and specs, and the README. I cross-checked them against the backend and frontend (health route, `DB_PATH` and `STATIC_DIR` handling, the chat-unavailable message, the heatmap fill colours, and the SSE status hook).

The implementation matches the plan on the points that matter most:
- Both start scripts publish on `127.0.0.1:8000` and mount the named volume.
- Stop removes only the container and keeps the volume.
- E2E containers use ports 8001 and 8002 on loopback, have no volume, and are named separately from the user's `finally` container.
- The spec assertions match the real test ids, error text, fill colours and status values.

No blockers. I did not read `necessity-review.md`, so no necessity assessment was made. The main weaknesses are that nothing enforces the "E2E never touches port 8000" rule, the E2E runner depends on the working directory, the stop scripts report success when nothing was stopped, and a stale compose file still binds port 8000.

I did not run podman, so everything below comes from reading the code.

## Warnings

### WR-01: Nothing stops E2E from running against the user's real app on port 8000

**File:** `test/playwright.config.ts:14,19`, `test/global-setup.ts:23-24`
**Issue:** `BASE_URL` and `NOKEY_URL` are accepted unchecked. Every test's `beforeEach` calls `POST /api/portfolio/reset`, which wipes cash, positions, trades, snapshots, chat and the watchlist. The project rule is that E2E must never touch port 8000 or the user's data. That rule currently lives only in one README sentence. A stray `BASE_URL=http://localhost:8000` (a natural value, since the app is documented at that address) destroys the user's data. Nothing refuses a non-loopback host either.
**Fix:** Add a guard at the top of `globalSetup`, before any request, so it runs before the first reset:
```ts
function assertSafe(raw: string): void {
  const u = new URL(raw);
  const loopback = ["127.0.0.1", "localhost", "[::1]"].includes(u.hostname);
  if (!loopback || u.port === "8000" || u.port === "") {
    throw new Error(`Refusing E2E against ${raw}: use a throwaway container, never port 8000`);
  }
}
assertSafe(base); assertSafe(nokey);
```

### WR-02: `e2e-containers.mjs` only works when the current directory is `test/`

**File:** `test/e2e-containers.mjs:28`
**Issue:** The build command is `podman build -t ... -f Containerfile ..`. Both `-f Containerfile` and the context `..` are relative to the shell's current directory, not to the script. The runner works through `npm run e2e:up` because npm sets the directory to `test/`.
- The file header documents `node e2e-containers.mjs up`, and it is natural to run `node test/e2e-containers.mjs up` from the repo root.
- In that case the context becomes the repo's parent directory. That sends every sibling project to the build daemon, ignores the repo's `.containerignore`, and the Containerfile `COPY frontend/` and `COPY backend/` steps then fail because those paths are not under the parent directory.
- `-f Containerfile` is also resolved against the current directory, so from `test/` it relies on podman finding the file in the context directory instead. I did not run podman to confirm that behaviour.

**Fix:** Resolve the paths from the script location:
```js
import { fileURLToPath } from "node:url";
import path from "node:path";
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
podman(["build", "-t", IMAGE, "-f", path.join(root, "Containerfile"), root]);
```

### WR-03: Stop scripts print "stopped" even when nothing was stopped

**File:** `scripts/stop_mac.sh:3-4`, `scripts/stop_windows.ps1:2-3`
**Issue:** `podman rm -f finally ... || true` (and the PowerShell `*> $null`) discards every error. If podman is not installed, the Podman machine is not running, or the removal genuinely fails, the script still prints "FinAlly stopped (data volume kept)". The user then believes the container is gone while it keeps the port. The only error the `|| true` was meant to tolerate is "no such container", which `--ignore` handles. `e2e-containers.mjs` already uses `--ignore`.
**Fix:**
```bash
podman rm -f --ignore finally >/dev/null
echo "FinAlly stopped (data volume kept)"
```
```powershell
podman rm -f --ignore finally | Out-Null
if ($LASTEXITCODE -ne 0) { exit 1 }
Write-Host "FinAlly stopped (data volume kept)"
```
Add `set -euo pipefail` to the bash script. The same silent-swallow pattern applies to the `podman rm -f finally` call in both start scripts (`start_mac.sh:17`, `start_windows.ps1:13`). Use `--ignore` there too, so a real failure shows up instead of the later `podman run` failing with a confusing name-conflict error.

### WR-04: Stale `test/compose.test.yml` still binds the app to host port 8000

**File:** `test/compose.test.yml:5-6` (untracked, outside the review list, but referenced by PLAN.md section 4 and 12)
**Issue:** Phase 7 replaced the compose-based E2E setup with `e2e-containers.mjs` on ports 8001 and 8002, but the old file remains in the working tree. It has `ports: "8000:8000"` on all interfaces (not loopback) and `build: ..`.
- If anyone follows the plan text (`podman compose -f test/compose.test.yml up`), the E2E app takes the user's port 8000 and the tests run there. That is the exact collision the phase was meant to remove.
- The README never mentions the file, and PLAN.md still describes it as the E2E mechanism, so the two are inconsistent.

**Fix:** Delete the file, or change it to `127.0.0.1:8001:8000` and keep it consistent with the runner. Update PLAN.md sections 4 and 12 to say the runner script replaces compose.

## Info

### IN-01: Image runs as root and has no HEALTHCHECK

**File:** `Containerfile:8-17`
**Issue:** The final stage never sets `USER`, so uvicorn runs as root inside the container. The plan describes `/api/health` as being "for Podman/deployment", but no `HEALTHCHECK` consumes it. The `globalSetup` health poll duplicates what a healthcheck would give.
**Fix:** Optionally create a non-root user that owns `/app/db`, and add:
```
HEALTHCHECK CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/api/health')"
```
A non-root user changes ownership semantics of the existing `finally-data` volume, so it is not a drop-in change.

### IN-02: `.containerignore` only excludes the root `.env`

**File:** `.containerignore:2`
**Issue:** The pattern `.env` matches only the file at the context root. The Containerfile does `COPY frontend/ ./`, so a developer's `frontend/.env.local` or `frontend/.env` is copied into the build stage. Next inlines `NEXT_PUBLIC_*` values into the static export, so a secret in those files would ship in the final image. The root `.env` is correctly excluded, and no known secret sits in the frontend today. This is hardening only.
**Fix:** Use `**/.env` and `**/.env.*`, and add `!.env.example` if it is ever needed in the build.

### IN-03: `globalSetup` health fetch has no per-request timeout

**File:** `test/global-setup.ts:5`
**Issue:** `fetch` has no `AbortSignal`. The README documents a Windows case of stale portproxy rules where the port accepts connections but never answers. In that case one `fetch` can hang indefinitely, so the 90 s `DEADLINE_MS` check in the loop is never reached and the run hangs without the clear error message.
**Fix:** `fetch(\`${url}/api/health\`, { signal: AbortSignal.timeout(2000) })`.

### IN-04: Default E2E URLs are duplicated in two files

**File:** `test/global-setup.ts:23-24`, `test/playwright.config.ts:14,19`, `test/e2e-containers.mjs:6-7`
**Issue:** Ports 8001 and 8002 and the `BASE_URL` / `NOKEY_URL` defaults are written separately in three places. Changing one without the others makes `globalSetup` wait on a different port than the tests use.
**Fix:** Move the ports and URLs into one small shared module, for example `test/e2e-env.mjs`, and import it from all three files.

### IN-05: Start scripts silently ignore unknown flags

**File:** `scripts/start_mac.sh:8`
**Issue:** The `case` has no default branch, so `--biuld` or `--Build` is accepted without warning and the user gets a stale image. `start_windows.ps1` rejects unknown parameters through `param()`, so the two scripts behave differently.
**Fix:** Add `*) echo "usage: start_mac.sh [--build] [--open]" >&2; exit 2 ;;`.

### IN-06: Weak or timing-dependent assertions in `app.spec.ts`

**File:** `test/e2e/app.spec.ts:86-89`
**Issue:** "Position keeps its price" asserts that the NVDA position row text changes within 15 s. The simulator ticks at 500 ms, but the row shows prices rounded to cents, and a small GBM step can leave a displayed price unchanged. The test is therefore slightly timing-dependent (a possible flake) rather than deterministic. It also does not assert that the price comes from the stream after removal, because the row also changes if only P&L changes.
**Fix:** Poll for the NVDA row text changing and also assert the connection stays `connected`. Alternatively assert on a `data-price` attribute of the row, if the component exposes one.

---

_Reviewed: 2026-11-23T23:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
