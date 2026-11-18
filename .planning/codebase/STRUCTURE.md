---
last_mapped_commit: 0244411a3df483378df7fed41f443c7424d5da18
last_mapped_at: 2026-11-18
---
# Codebase Structure

**Analysis Date:** 2026-11-18

## Directory Layout

```
finally/
├── backend/                 # uv Python project (FastAPI)
│   ├── app/
│   │   ├── __init__.py
│   │   ├── market/          # Implemented market data subsystem
│   │   ├── llm/             # Empty (planned)
│   │   ├── routes/          # Empty (planned)
│   │   └── services/        # Empty (planned)
│   ├── db/                  # Empty (planned schema/seed)
│   ├── tests/               # pytest; tests/market/ mirrors app/market/
│   ├── market_data_demo.py  # Demo script
│   ├── pyproject.toml, uv.lock, README.md, CLAUDE.md
├── frontend/                # Empty (planned Next.js static export)
├── planning/                # PLAN.md, MARKET_DATA_SUMMARY.md, archive/
├── test/                    # Playwright deps only (node_modules tracked); no specs yet
├── .claude/                 # GSD agents/commands/skills (tooling)
├── .github/workflows/       # claude.yml, claude-code-review.yml
├── .planning/codebase/      # These maps
├── .env.example, .gitignore, CLAUDE.md, README.md, LICENSE
```

Not yet present: `scripts/`, `db/`, `Dockerfile`.

## Directory Purposes

**`backend/app/market/`:**
- Contains: `interface.py`, `models.py`, `cache.py`, `simulator.py`, `massive_client.py`, `factory.py`, `stream.py`, `seed_prices.py`, `__init__.py` (public exports).

**`backend/tests/market/`:**
- `test_cache.py`, `test_contract.py`, `test_factory.py`, `test_massive.py`, `test_models.py`, `test_simulator.py`, `test_simulator_source.py`, `test_stream.py`; shared fixtures in `backend/tests/conftest.py`.

## Key File Locations

**Entry Points:** none for the app yet; `backend/market_data_demo.py` for demo.
**Configuration:** `backend/pyproject.toml` (hatchling, pytest config), `.env.example`.
**Core Logic:** `backend/app/market/`.
**Testing:** `backend/tests/`.

## Naming Conventions

**Files:** snake_case modules; tests `test_<module>.py`.
**Directories:** lowercase; test tree mirrors the app package.
**Classes:** PascalCase (`PriceCache`, `SimulatorDataSource`); implementations named `<Provider>DataSource`.

## Where to Add New Code

**New feature (service):** `backend/app/services/<name>.py`; tests `backend/tests/services/test_<name>.py`.
**New API route:** `backend/app/routes/<name>.py` as a router factory/`APIRouter` under `/api`.
**LLM code:** `backend/app/llm/`.
**DB schema/seed:** `backend/db/`, initialised in the FastAPI lifespan handler.
**Market provider:** subclass `MarketDataSource` in `backend/app/market/`, register in `factory.py`.
**Frontend:** `frontend/`. **E2E:** `test/`. **Scripts:** `scripts/`.

## Special Directories

**`backend/app/*/__pycache__`:** generated, not committed.
**`test/node_modules/`:** committed in git (unusual; consider ignoring).
**`.claude/`:** GSD tooling, committed.

---

*Structure analysis: 2026-11-18*
