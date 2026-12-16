# AGENTS.md: Turaq repository harness

Turaq: long-term rentals in Almaty with the full monthly cost in KZT. Course final project; requirements in `presentation/source/final-project-requirements.md`.

## Read first
- Product and scope: `docs/specs/PRD.md`, cuts in `docs/product/ceo-review.md`
- Contract: `docs/specs/openapi.yaml` (OpenAPI 3.1, generated from the API, never edited by hand)
- Invariants: `docs/specs/DATA_MODEL.md`, `docs/specs/ACCEPTANCE.md`
- Decisions: `docs/adr/`

## Layout and boundaries
| Path | Owns | Must not |
|---|---|---|
| `backend/app/costs.py` | monthly cost maths (pure) | do I/O |
| `backend/app/models.py` + `backend/migrations/` | schema; forward-only migrations | edit an applied migration |
| `backend/app/routers/` | HTTP layer, auth checks | call external APIs directly (use `app/integrations`) |
| `backend/app/integrations/` | external clients via `ResilientClient` | be called without timeout, retry and breaker |
| `frontend/` | UI; talks to the API only through the generated client | hand-write API types |
| `load-testing/` | k6 suite | load `/healthz` |
| `presentation/` | defense deck | contain numbers without a source in `presentation/audit/evidence-register.md` |

## Commands (verified 2026-12-11 on Windows + Git Bash and in GitHub Actions)
```bash
docker run -d --name turaq-pg -e POSTGRES_USER=turaq -e POSTGRES_PASSWORD=turaq-local -e POSTGRES_DB=turaq -p 55432:5432 postgres:17-alpine
docker exec turaq-pg psql -U turaq -c "CREATE DATABASE turaq_test"
cd backend
uv sync
uv run alembic upgrade head && uv run alembic check   # migrations match models
uv run ruff check . && uv run ruff format --check .
uv run mypy app                                       # strict
uv run pytest -q                                      # requires TURAQ_TEST_DATABASE_URL (see README)
uv run python -m scripts.export_openapi               # regenerate the contract after API changes
uv run uvicorn app.main:app --port 8000
```
Load smoke: `k6 run -e TIER=1K -e BASE_URL=http://localhost:8000 load-testing/k6/protocol.js`

## Rules
1. Every change starts from a labelled GitHub Issue; branch `<area>/<issue>-<slug>`; PR body says `Closes #n`. Never push to `main`.
2. Change the API, then regenerate `openapi.yaml` and frontend types in the same PR. CI fails on drift.
3. Every bug fix starts with a failing test.
4. External calls go through `ResilientClient`; tests use recorded fixtures, never the live network.
5. No secrets in Git or logs; `.env.example` only. Logs carry `trace_id`, never emails or tokens.
6. Do not fabricate evidence: interviews, users, metrics and load results are recorded only from real runs, with the environment stated.
7. Budgets for agent runs: see `docs/agents/ORCHESTRATOR.md`.
