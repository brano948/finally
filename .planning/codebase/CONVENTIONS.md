---
last_mapped_commit: 015b4f3d6409b16b23d6d51b7060e19de71a4767
last_mapped_at: 2026-11-18
---
# Coding Conventions

**Analysis Date:** 2026-11-18

## Naming Patterns

**Files:**
- Python: `snake_case.py`, one concern per module (`backend/app/services/portfolio.py`, `backend/app/market/seed_prices.py`).
- React components: `PascalCase.tsx` in `frontend/components/` (`PositionsTable.tsx`, `TradeBar.tsx`).
- TS libs/hooks: lowercase or camelCase in `frontend/lib/` (`api.ts`, `format.ts`, `usePrices.ts`).
- Tests: `test_*.py` (backend), `*.test.tsx` (frontend), `*.spec.ts` (E2E).

**Functions:**
- Python `snake_case`, verbs (`execute_trade`, `apply_buy`, `normalize_ticker`). TS `camelCase` (`liveTotal`, `appendPoint`, `pnlFill`).

**Variables/Constants:**
- Python module constants `UPPER_SNAKE` (`DEFAULT_USER`, `STARTING_CASH`, `EPSILON` in `backend/app/config.py`, `backend/app/services/portfolio.py`). TS constants `UPPER_SNAKE` (`MAX_POINTS`).

**Types:**
- Python classes `PascalCase` (`AppError`, `GBMSimulator`, `TradeRequest`). TS types/interfaces `PascalCase` in `frontend/lib/types.ts`.

## Code Style

**Formatting:**
- Python: ruff, `line-length = 100`, `target-version = "py312"` (`backend/pyproject.toml`). Double quotes, type hints on signatures.
- TS: 2-space indent, double quotes, semicolons, trailing commas.

**Linting:**
- Python: ruff rules `E, F, I, N, W`, `E501` ignored.
- Frontend: ESLint 9 flat config extending `eslint-config-next/core-web-vitals` and `/typescript` (`frontend/eslint.config.mjs`); run `npm run lint`.
- Styling: Tailwind utility classes with custom theme tokens (`border-line`, `bg-panel`, `text-muted`) as in `frontend/components/Panel.tsx`.

## Import Organization

**Order (Python, ruff isort):** stdlib, third-party (`fastapi`, `pydantic`), first-party `app.*` absolute imports.
```python
from datetime import UTC, datetime, timedelta

from app.config import DEFAULT_USER, STARTING_CASH
from app.db import Database
```
**Order (TS):** external packages, then `@/` aliased project modules, then `import type`.

**Path Aliases:** `@/` maps to `frontend/` root (`frontend/vitest.config.ts`, `frontend/tsconfig.json`). Lib files use relative `./types`.

## Error Handling

- Business failures raise `AppError(code, detail)` (`backend/app/errors.py`); a single handler renders `{"error": code, "detail": text}` with the status from the `STATUS` map. Add new codes to `STATUS`.
- Services own validation (`normalize_ticker`, `normalize_quantity` in `backend/app/services/tickers.py`); routes stay thin and do not catch exceptions.
- Trades run in one transaction via `async with db.write() as conn`; `try/finally` is used for follow-up sync (`sync_tracked`).
- LLM fallbacks log a warning and try the next strategy (`backend/app/llm/client.py`).
- Frontend: `call<T>()` in `frontend/lib/api.ts` throws `Error(body.detail ?? body.error)`; UI surfaces the message.
- Do not add defensive try/except beyond these (project rule: no over-engineering).

## Logging

- Python `logging`, `logger = logging.getLogger(__name__)` per module; `basicConfig(level=INFO)` in `backend/app/main.py`. Use `%s` lazy formatting. No emojis in logs or prints.

## Comments

- Short one-line docstrings on every module and function (`"""Fill a market order at the cached price. Shared by the API and the LLM."""`). Few inline comments.
- TS uses `/** ... */` on non-obvious helpers (`call` in `frontend/lib/api.ts`).

## Function Design

- Small, single-purpose functions; services split into `apply_buy`/`apply_sell` helpers.
- Services take dependencies explicitly (`db`, `cache`, `source`); routes pull them from `request.app.state`.
- Return plain dicts shaped to the API contract (rounded money to 2 dp). Single service function shared by manual and LLM paths.
- React: function components with typed inline props, hooks in `frontend/lib/`.

## Module Design

- Packages re-export via `__init__.py` (`from app.db import Database`, `from app.market import PriceCache`).
- Routers: `APIRouter(prefix="/api/...")` per file in `backend/app/routes/`, request bodies as pydantic `BaseModel`.
- Frontend: named exports (`export function Panel`), the API surface is one `api` object.
- DB access uses the `DEFAULT_USER` constant, never a literal `"default"`.

---

*Convention analysis: 2026-11-18*
