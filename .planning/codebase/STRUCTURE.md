---
last_mapped_commit: 015b4f3d6409b16b23d6d51b7060e19de71a4767
last_mapped_at: 2026-11-18
---
# Codebase Structure

**Analysis Date:** 2026-11-18

## Directory Layout

```
finally/
├── backend/                 # FastAPI uv project
│   ├── app/
│   │   ├── main.py          # create_app, lifespan, SPA fallback
│   │   ├── config.py        # env + constants
│   │   ├── errors.py        # AppError + handler
│   │   ├── db/              # database.py, schema.sql
│   │   ├── routes/          # health, portfolio, watchlist, chat
│   │   ├── services/        # portfolio, watchlist, chat, tracking, pricing, snapshots, tickers
│   │   ├── market/          # interface, cache, simulator, massive_client, factory, stream, models, seed_prices
│   │   └── llm/             # client, mock, schema
│   ├── tests/               # api/, db/, market/ (pytest)
│   ├── market_data_demo.py
│   └── pyproject.toml, uv.lock
├── frontend/                # Next.js (static export)
│   ├── app/                 # layout.tsx, page.tsx, globals.css
│   ├── components/          # Header, Watchlist, Sparkline, MainChart, Heatmap, PnlChart, PositionsTable, TradeBar, ChatPanel, Panel
│   ├── lib/                 # api.ts, usePrices.ts, types.ts, format.ts
│   └── __tests__/           # vitest
├── test/                    # Playwright e2e (e2e/app.spec.ts), e2e-containers.mjs
├── scripts/                 # start/stop for mac (.sh) and windows (.ps1)
├── db/                      # local SQLite file (gitignored)
├── planning/                # PLAN.md and agent docs
├── Containerfile            # Node 22 -> Python 3.12 multi-stage
└── .planning/               # GSD artifacts
```

## Directory Purposes

**`backend/app/routes/`:** One module per resource, each exposing `router`; registered in `main.py`.
**`backend/app/services/`:** Functions taking `(db, cache, source, ...)`; no HTTP types.
**`backend/app/market/`:** Public API re-exported in `market/__init__.py`.
**`frontend/components/`:** One component per file, PascalCase; receive props from `page.tsx`.
**`frontend/lib/`:** Non-visual code (fetch wrapper, SSE hook, types).

## Key File Locations

**Entry Points:** `backend/app/main.py`, `frontend/app/page.tsx`
**Configuration:** `backend/app/config.py`, `backend/pyproject.toml`, `frontend/next.config.ts`, `frontend/vitest.config.ts`, `test/playwright.config.ts`
**Core Logic:** `backend/app/services/portfolio.py`, `backend/app/services/chat.py`, `backend/app/market/`
**Schema:** `backend/app/db/schema.sql`
**Testing:** `backend/tests/`, `frontend/__tests__/watchlist.test.tsx`, `test/e2e/app.spec.ts`

## Naming Conventions

**Files:** Python `snake_case.py`; React components `PascalCase.tsx`; lib/hooks `camelCase.ts` (`usePrices.ts`); backend tests `test_*.py`.
**Directories:** lowercase; backend tests mirror area (`tests/market`).

## Where to Add New Code

**New endpoint:** logic in `backend/app/services/<name>.py`, route in `backend/app/routes/<name>.py`, register in the router tuple in `backend/app/main.py`; tests in `backend/tests/api/`.
**New error code:** add to `STATUS` in `backend/app/errors.py`.
**New market source:** subclass `MarketDataSource`, wire in `backend/app/market/factory.py`.
**New UI panel:** `frontend/components/<Name>.tsx` using `Panel.tsx`, compose in `frontend/app/page.tsx`; API call in `frontend/lib/api.ts`, types in `frontend/lib/types.ts`.
**Schema change:** edit `backend/app/db/schema.sql` (applied via `executescript` at startup).
**E2E:** `test/e2e/`.

## Special Directories

**`backend/static/` / `/app/static`:** exported frontend (built, not committed); located via `STATIC_DIR`.
**`db/`:** SQLite file for local runs; gitignored, `.gitkeep` kept.
**`backend/.pytest_cache`, `.ruff_cache`, `frontend/.next`, `frontend/out`:** generated, not committed.

---

*Structure analysis: 2026-11-18*
