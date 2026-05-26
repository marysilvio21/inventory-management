# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Factory Inventory Management System demo — Vue 3 + Vite frontend, Python FastAPI backend, in-memory mock data loaded from JSON files (no database).

## Critical Tool Usage Rules

**Subagents**
- **vue-expert** — MANDATORY: any time you create or significantly modify a `.vue` file, delegate to this agent. Also for reactivity/state issues and component design.
- **code-reviewer** — Run after writing significant code.
- **Explore** — For locating code or answering "where is X" across the repo.

**Skills**
- **backend-api-test** — Use when writing or modifying tests under `tests/backend/`.

**MCP**
- Use `mcp__github__*` for all GitHub operations (issues, PRs, etc.). Local branches are the only exception — use `git checkout -b`.
- Use `mcp__playwright__*` for browser testing against `http://localhost:3000` (frontend) and `http://localhost:8001` (API).

## Commands

```bash
# One-command start (macOS/Linux); installs deps on first run
./scripts/start.sh
./scripts/stop.sh

# Backend (port 8001, docs at /docs)
cd server && uv venv && uv sync && uv run python main.py

# Frontend (port 3000)
cd client && npm install && npm run dev

# Frontend production build → client/dist/
cd client && npm run build

# Tests (run from tests/ — pytest.ini sets testpaths=backend)
cd tests && uv run pytest -v
cd tests && uv run pytest backend/test_inventory.py -v                              # one file
cd tests && uv run pytest backend/test_inventory.py::TestInventoryEndpoints -v      # one class
cd tests && uv run pytest backend/test_inventory.py::TestInventoryEndpoints::test_get_all_inventory -v   # one test
cd tests && uv run pytest --cov=../server --cov-report=html                         # coverage
```

The frontend has no test runner configured. The `scripts/` shell helpers are macOS/Linux only — on Windows, run the manual commands in separate terminals.

## Architecture

**Data flow:** Vue view → `useFilters()` composable → `client/src/api.js` → FastAPI endpoint (`server/main.py`) → `apply_filters()` / `filter_by_month()` against in-memory lists → Pydantic-validated response → computed properties in the Vue component.

**Backend (`server/main.py`)**
- Single-file FastAPI app. All endpoints, Pydantic models, and filter helpers live here.
- `mock_data.py` loads every JSON file in `server/data/` at import time. Mutations are in-memory only and a process restart reloads from disk — there is no persistence.
- Two shared filter helpers handle every endpoint: `apply_filters(items, warehouse, category, status)` and `filter_by_month(items, month)`. Convention: a filter value of `'all'` (string) or `None` means "no filter" — endpoints must check for `'all'` explicitly, not just truthiness.
- Month filter accepts either `YYYY-MM` (matches `order_date` substring) or `Q1-2025`..`Q4-2025` (via `QUARTER_MAP`). Inventory has no time dimension, so its endpoints do not accept `month`.
- CORS is wide open (`allow_origins=["*"]`) — fine for the demo, not for production.

**Frontend (`client/src/`)**
- Composition API only. Router defined inline in `main.js` with routes for `/`, `/inventory`, `/orders`, `/demand`, `/spending`, `/reports`.
- `composables/useFilters.js` uses **module-level refs** (singleton pattern) so filter state is shared across every view and the global `FilterBar` component. `getCurrentFilters()` maps `selectedPeriod` → API `month` param.
- Views in `views/*.vue` are page-level; reusable detail views are modals under `components/*Modal.vue`. New per-item detail UIs follow the modal pattern, not a new route.
- `api.js` is the single axios client; centralize new endpoints here. Loading/error state is owned by the view, not the API client.
- i18n via `composables/useI18n.js` with `locales/en.js` and `locales/ja.js`. Currency formatting helpers in `utils/currency.js`.

**API client / server drift (gotcha)**
`client/src/api.js` currently calls several endpoints that **do not exist in `server/main.py`**: `getTasks`, `createTask`, `deleteTask`, `toggleTask`, `createPurchaseOrder`, `getPurchaseOrderByBacklogItem`. When wiring UI to these, either implement the backend endpoint first or expect a 404. Don't assume the api.js method is a contract.

**Nested CLAUDE.md**
- `client/CLAUDE.md` — Vue 3 conventions, reactivity pitfalls, chart/SVG patterns, styling.
- `server/CLAUDE.md` — endpoint patterns, Pydantic conventions, filter idioms.
Read these when working in that subtree.

## Project-Specific Conventions

- **v-for keys:** never use array index — use `sku`, `id`, `month`, etc. The list data is filtered/reordered constantly and index-keys cause stale DOM.
- **Date parsing:** always validate `new Date(...)` before calling `.getMonth()` etc. Order dates are strings from JSON.
- **Pydantic models:** when JSON shape in `server/data/` changes, the matching model in `main.py` must change too — otherwise responses 500 on validation.
- **Revenue goals (hardcoded in dashboard math):** $800K/month single-month target, $9.6M YTD when all months selected.

## Design System (UI)
- Palette: slate/gray — `#0f172a`, `#64748b`, `#e2e8f0`. Status colors: green / blue / yellow / red.
- Charts are hand-rolled SVG; layout is CSS Grid. No external chart library.
- **No emojis in the UI.**

## File Map
- `server/main.py` — all endpoints + Pydantic models
- `server/mock_data.py` — JSON loaders (restart to reload)
- `server/data/*.json` — source data
- `server/generate_data.py` — regenerates JSON fixtures
- `client/src/api.js` — single axios client
- `client/src/composables/useFilters.js` — shared filter state (singleton)
- `client/src/views/*.vue` — page-level components
- `client/src/components/*Modal.vue` — detail modals
- `client/src/App.vue` — global styles
- `tests/backend/` — pytest suite using FastAPI TestClient
