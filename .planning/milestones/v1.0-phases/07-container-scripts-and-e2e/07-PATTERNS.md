# Phase 7: Container, Scripts and E2E - Pattern Map

**Mapped:** 2026-11-23
**Files analyzed:** 15
**Analogs found:** 15 / 15 (13 are untracked drafts; the draft is its own analog, and RESEARCH.md Patterns 1-5 and the D11 table give the target form)

All 'analog' paths below are tracked source or the untracked drafts named in the brief. No gitignored mirror paths are used. Test ids and aria labels come from tracked `frontend/components/*.tsx` (verified by RESEARCH D11).

## File Classification

| File | Status | Role | Data Flow | Analog | Match |
|------|--------|------|-----------|--------|-------|
| `Containerfile` | draft, edit | config (image) | batch build | itself (17 lines) | exact |
| `.containerignore` | draft, edit | config | batch | itself | exact |
| `.gitattributes` | NEW | config | - | none | no analog |
| `scripts/start_mac.sh` | draft, edit | script | request-response (CLI) | itself | exact |
| `scripts/stop_mac.sh` | draft, unchanged | script | CLI | itself | exact |
| `scripts/start_windows.ps1` | draft, edit | script | CLI | itself, mirrors start_mac.sh | exact |
| `scripts/stop_windows.ps1` | draft, unchanged | script | CLI | itself | exact |
| `test/compose.test.yml` | draft, rewrite | config | batch | itself | role-match |
| `test/playwright.config.ts` | draft, rewrite | config | - | itself | exact |
| `test/global-setup.ts` | NEW | utility | polling | `test/playwright.config.ts` conventions | partial |
| `test/e2e/app.spec.ts` | draft, edit | test | request-response, streaming | itself | exact |
| `test/e2e/nokey.spec.ts` | NEW | test | request-response | `test/e2e/app.spec.ts` | exact |
| `test/package.json` | draft, edit | config | - | itself | exact |
| `README.md` | tracked, edit | doc | - | itself (70 lines) | exact |
| `.gitignore` | tracked, edit | config | - | itself (ends at line 70 with `prior-impl/`) | exact |

## Pattern Assignments

### `Containerfile` (draft lines 1-17): three edits only
- Line 9: change `ghcr.io/astral-sh/uv:latest` to `ghcr.io/astral-sh/uv:0.13.9`.
- Line 17: append `"--timeout-graceful-shutdown", "3"` to CMD.
- Keep everything else. The draft already has the layout RESEARCH verified:
```dockerfile
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY backend/app ./app
COPY --from=frontend /build/out ./static
ENV STATIC_DIR=/app/static DB_PATH=/app/db/finally.db PATH="/app/.venv/bin:$PATH"
```
Verify afterwards with: `grep -c "FROM node:22-slim\|FROM python:3.12-slim\|uv:0.13.9\|\"--workers\", \"1\"" Containerfile` (expect 4).

### `.containerignore` (draft lines 1-11)
Existing entries to keep: `.git`, `.env`, `.claude`, `.planning`, `**/node_modules`, `**/__pycache__`, `**/.venv`, `frontend/out`, `frontend/.next`, `test`, `db`. Append one entry per line: `NUL`, `prior-impl`, `.gsd`, `.ruff_cache`, `**/.pytest_cache`. Keep `.env` excluded (security control).

### `.gitattributes` (NEW)
No analog (none exists). Content from RESEARCH Pitfall 7: `*.sh text eol=lf`. The orchestrator, not the executor, does the `git add --chmod=+x` on the two `.sh` files.

### `scripts/start_mac.sh` (role: script)
Edit the draft (lines 3-18). Changes: add the `.env` guard before the build, swap line 11's `podman image inspect finally >/dev/null 2>&1` for `podman image exists finally`, and change line 16's publish to `-p 127.0.0.1:8000:8000`. Keep lines 1-9, 15, 17, 18.
```bash
[ -f .env ] || { echo "Missing .env: copy .env.example to .env first" >&2; exit 1; }
if [ "$BUILD" = 1 ] || ! podman image exists finally; then
  podman build -t finally .
fi
podman rm -f finally >/dev/null 2>&1 || true
podman run -d --name finally -p 127.0.0.1:8000:8000 -v finally-data:/app/db --env-file .env finally >/dev/null
```
`set -euo pipefail` (line 3) already stops on a failed `podman run`.

### `scripts/start_windows.ps1` (role: script)
Rewrite lines 3-11 per RESEARCH Pattern 3. Remove `$ErrorActionPreference = "Stop"` (line 3; it kills PS 5.1 on redirected native stderr). Keep line 1-2 (header comment, `param([switch]$Build, [switch]$Open)`), `Set-Location (Join-Path $PSScriptRoot "..")`, the `Write-Host` URL line and the `Start-Process` line.
```powershell
if (-not (Test-Path .env)) { Write-Host "Missing .env: copy .env.example to .env first"; exit 1 }
podman image exists finally
if ($Build -or $LASTEXITCODE -ne 0) {
  podman build -t finally .
  if ($LASTEXITCODE -ne 0) { exit 1 }
}
podman rm -f finally *> $null
podman run -d --name finally -p 127.0.0.1:8000:8000 -v finally-data:/app/db --env-file .env finally | Out-Null
if ($LASTEXITCODE -ne 0) { exit 1 }
```
Caveat to check when editing: `podman rm -f finally *> $null` is the draft's own line 10 and is unchanged. Without `ErrorActionPreference=Stop` it does not throw in 5.1.

### `scripts/stop_mac.sh`, `scripts/stop_windows.ps1`
Unchanged (RESEARCH B5: idempotent, volume kept). Excerpts for reference:
```bash
podman rm -f finally >/dev/null 2>&1 || true
```
```powershell
podman rm -f finally *> $null
```

### `test/compose.test.yml` (rewrite, draft is 9 lines with one service)
Replace with RESEARCH Pattern 4: top-level `name: finally-e2e`; services `app` (`127.0.0.1:8001:8000`, `LLM_MOCK: "true"`) and `app-nokey` (`127.0.0.1:8002:8000`, `LLM_MOCK: "false"`); both `build: { context: .., dockerfile: Containerfile }` and `image: localhost/finally-e2e:latest`. No volume, no `env_file`, no `ANTHROPIC_*`. Draft header comment style to keep:
```yaml
# App container for Playwright E2E tests (mock LLM). Run from the repo root:
#   podman compose -f test/compose.test.yml up -d --build
```
Update the comment to the runner decided in Open Question 1 (`uvx podman-compose@1.6.0 -f test/compose.test.yml ...` if approved).

### `test/playwright.config.ts` (rewrite)
Keep the draft's skeleton (draft lines 1-9) and add `expect`, `globalSetup`, and two projects, per RESEARCH Pattern 5. Move `baseURL` from `use` into the projects; default `http://localhost:8001` (mock, env `BASE_URL`) and `http://localhost:8002` (nokey, env `NOKEY_URL`). Draft lines to keep:
```ts
import { defineConfig } from "@playwright/test";
export default defineConfig({ testDir: "./e2e", workers: 1, timeout: 30_000, ... });
```
`workers: 1` is mandatory (shared DB, reset in every test). Draft default port 8000 changes to 8001.

### `test/global-setup.ts` (NEW; global-setup, polling)
Analog: RESEARCH Pattern 5 text (no code excerpt in the repo). Behaviour: for each of the two base URLs poll `GET {url}/api/health` once per second for up to 90 s, throw if either never answers. Use `fetch` (Node 22+) and default-export an async function, matching `export default defineConfig` style of the config. Health endpoint returns `{"status":"ok"}`.

### `test/e2e/app.spec.ts` (edit; 98 lines; fixes from D11)
Keep lines 1-16 (the `money` helper, `beforeEach`, `buy` helper) and the structure of each test. Apply these edits:

- `beforeEach` (line 7): assert `(await request.post("/api/portfolio/reset")).ok()` is true. Line 9's `status-dot` `toHaveAttribute("title","connected")` stays.
- Draft lines 22 and 37 and 87 (`expect(await money(page,"cash")).toBe(10000)` etc.) race against the `--` placeholder. Replace with:
```ts
await expect(page.getByTestId("cash")).toHaveText("$10,000.00");
```
and for less-than or greater-than checks use `expect.poll(() => money(page, "cash")).toBeLessThan(10000)`.
- Fresh start test (lines 18-24): add a check that all 10 `watch-*` rows contain `$`, and a poll that `main-chart` `data-points` grows (`Number(await page.getByTestId("main-chart").getAttribute("data-points"))`).
- Buy/sell test (lines 34-44): delete lines 38-39 (the blank-form Sell click yields a 400). After the sell assert `pos-AAPL` count 0, cash increased (poll), `heat-AAPL` count 0.
- P&L (draft lines 56-58, `pnl-chart` `data-points` `> 1`): broken. Read `data-points` before the trade and assert `toBeGreaterThan(before)` after the buy and again after the sell (each trade inserts exactly one snapshot).
- Chat test (draft line 64): keep `chat-action` containing `Executed: buy 1 AAPL`; add `getByTestId("chat-assistant").last()` containing `Buying 1 AAPL for you.`.
- Held-ticker test (lines 72-78): give the price poll `timeout: 15_000`.
- Reset test (lines 84-87): after reset add `await expect(page.locator('[data-testid^="watch-"]')).toHaveCount(10)`.
- SSE test (lines 91-97): replace entirely with the fulfill-then-block technique in RESEARCH "Code Examples". It uses `page.route("**/api/stream/prices", ...)` with `calls` and `blocked` counters, asserts `status-dot` title is `not "connected"`, then `"disconnected"` (timeout 10 s), then `"connected"` (timeout 15 s) after `blocked = false`, then `main-chart` `data-points` grows.

Selector contract (tracked frontend, from D11): `status-dot` (Header.tsx:45), `cash` (Header.tsx:31), `watch-<T>` (Watchlist.tsx:41), `pos-<T>` (PositionsTable.tsx:49), `heat-<T>` (Heatmap.tsx:25), `pnl-chart`/`main-chart` with `data-points`, `trade-message`, `chat-action`, `chat-assistant`, `chat-error`. Labels: `trade ticker`, `trade quantity`, `add ticker`, `remove <T>`, `chat message`. Buttons: `Buy`, `Sell`, `Add`, `Send`, `Reset portfolio`.

### `test/e2e/nokey.spec.ts` (NEW; exact analog `test/e2e/app.spec.ts`)
Copy the import line and the `request.post("/api/portfolio/reset")` + `page.goto("/")` opening from `app.spec.ts` lines 1-10. Body is the "Missing-token spec" in RESEARCH Code Examples: assert `cash` has text `$10,000.00`, send chat `hello` through `getByLabel("chat message")` + button `Send`, expect `chat-error` to contain `missing ANTHROPIC_AUTH_TOKEN`, expect `watch-AAPL` to contain `$`, then buy 1 AAPL via the trade labels and expect `pos-AAPL` visible. Matched by the `nokey` project only (port 8002).

### `test/package.json` (edit; draft has only `"test": "playwright test"`)
Draft:
```json
{ "name": "finally-e2e", "private": true,
  "scripts": { "test": "playwright test" },
  "devDependencies": { "@playwright/test": "^1.65.1" } }
```
Add `e2e:up` (down then `up -d --build`) and `e2e:down`, using the approved runner (`uvx podman-compose@1.6.0 -f compose.test.yml ...`, paths are relative to `test/` when run through npm; the compose `context: ..` is relative to the compose file). If the user rejects the runner, use the plain `podman build`/`podman run` fallback from RESEARCH D9. Generate and commit `test/package-lock.json` only after the SUS checkpoint.

### `README.md` (edit; currently 70 lines, tracked; keep at about 80 or fewer)
Per RESEARCH E15 and DEPLOY-07, ensure it covers: copy `.env.example` to `.env` (no quotes, no spaces around `=`); start commands and flags for both OSes (`scripts/start_mac.sh [--build] [--open]`, `scripts\start_windows.ps1 [-Build] [-Open]`, with the `powershell -ExecutionPolicy Bypass -File` fallback); first run uses `--build`; the Windows portproxy note ("If http://localhost:8000 does not answer, run `netsh interface portproxy show v4tov4`..."); local dev with the Next.js `/api` rewrite and `npm run dev`; E2E commands (`cd test && npm ci && npx playwright install chromium`, compose up, `npx playwright test`, compose down). Remove the stale Status lines ("9 E2E tests pass", "key expired"). Grep check: `grep -n "start_windows.ps1\|portproxy\|npm run dev\|localhost:8000" README.md`.

### `.gitignore` (edit)
Append, following the existing commented-block style (see lines `# Phase 2-6 code ...` / `prior-impl/` at the end, and `test/test-results/`, `test/playwright-report/` at lines ~68-69): add `node_modules/` (root rule; `test/node_modules` is currently not ignored, 62 files are tracked). Untracking via `git rm -r --cached` is an orchestrator step, not an executor step.

## Shared Patterns

### Loopback-only publish
**Apply to:** `scripts/start_mac.sh`, `scripts/start_windows.ps1`, `test/compose.test.yml`.
Use `127.0.0.1:HOST:8000`. Windows `localhost` resolves to `::1` first, and the default publish binds only `[::1]` through wslrelay (RESEARCH C8). Ports: 8000 app, 8001 mock E2E, 8002 nokey E2E.

### PowerShell 5.1 safety
**Apply to:** both `.ps1` files. No `$ErrorActionPreference = "Stop"`; test native results with `$LASTEXITCODE`; use `podman image exists`.

### Secrets stay out of the image and tests
**Apply to:** `.containerignore`, `compose.test.yml`. `.env` ignored in the build context; the compose services have no `env_file` and no `ANTHROPIC_*`. Never read `.env`.

### Web-first assertions
**Apply to:** `app.spec.ts`, `nokey.spec.ts`. Use `toHaveText`, `toHaveAttribute`, `expect.poll`; never `expect(await innerText())` for values that load asynchronously.

### Per-test isolation
**Apply to:** both specs. `request.post("/api/portfolio/reset")` plus `page.goto("/")` in `beforeEach`; `workers: 1`.

## No Analog Found

| File | Role | Reason |
|------|------|--------|
| `.gitattributes` | config | No such file exists; content is one line from RESEARCH Pitfall 7 |
| `test/global-setup.ts` | utility | No existing Playwright global setup; follow RESEARCH Pattern 5 description |

## Metadata

**Analog search scope:** repo root, `scripts/`, `test/`, RESEARCH.md audit of `frontend/components`, backend routes
**Files scanned:** the 15 listed plus RESEARCH.md; frontend and backend excerpts taken from RESEARCH D11 evidence, not re-read
**Pattern extraction date:** 2026-11-23
