---
name: openapi-drift-auditor
description: Audits the Turaq OpenAPI 3.1 contract for drift. It regenerates docs/specs/openapi.yaml from the FastAPI app into a temp file, diffs it against the committed contract with an additive vs breaking classification per operation and schema property, checks operationIds, and regenerates frontend TypeScript types (openapi-typescript) to diff against frontend/src/api/schema.d.ts when a frontend exists. Use after any change to backend/app/routers, backend/app/schemas.py or backend/app/main.py, before opening a PR, when CI's drift gate fails, or when asked "is the contract in sync".
---

# OpenAPI drift auditor

`docs/specs/openapi.yaml` is the single source of truth between backend and frontend
(requirements 2.1 and 2.7). CI on `main` already fails on drift with `git diff --exit-code`. This
skill runs the same comparison locally, without overwriting anything, and says what changed
and whether it breaks clients.

## When to trigger

- A diff touches `backend/app/routers/*`, `backend/app/schemas.py`, `backend/app/main.py`, or
  any Pydantic model used in a response.
- CI reports `docs/specs/openapi.yaml is out of date` or `frontend types are out of date`.
- Before the orchestrator `deploy_dev` node opens a PR that changes the API.
- Someone asks about contract sync, breaking API changes, or typed client regeneration.

## Workflow

1. From the repository root:
   `uv run --project backend python .agents/skills/openapi-drift-auditor/audit_drift.py`
   (`--project backend` provides PyYAML and the app. The export runs inside `backend/`.)
2. Read section 1.
   - `PASS: no drift`: nothing to do.
   - `additive: ...` lines only: regenerate and commit the contract in the same PR
     (`cd backend && uv run python -m scripts.export_openapi`).
   - Any `BREAKING:` line (operation or schema property removed): stop. Either restore it or
     record the break in `docs/specs/PRD.md` / an ADR, bump the API version, and tell the
     frontend owner. Never commit a breaking contract change silently.
3. Section 2: a missing or duplicate `operationId` breaks generated client method names. Set
   `operation_id=` on the route.
4. Section 3: with a frontend, regenerate types (`cd frontend && npm run gen:api`) and commit
   `src/api/schema.d.ts`. Without one, the line says `frontend absent`, which is expected
   today.
5. Paste the report into the PR under "Contract".

To compare against another contract (an older release, a PR base), pass
`--committed path/to/openapi.yaml`.

## Checklist

- [ ] `RESULT: PASS`, or every difference explained in the PR
- [ ] No `BREAKING:` line without an ADR or PRD note and a version bump
- [ ] Contract and generated types committed in the same PR as the route change
- [ ] Every new route has `operation_id`, `response_model` and documented error responses
      (`responses={404: {"model": Problem}}`)
- [ ] Acceptance criteria for the new route are in `docs/specs/ACCEPTANCE.md`

## Helper

`audit_drift.py`: read-only. It exports to a temp dir and uses `difflib` plus a structural
comparison of `paths` and `components.schemas`. Exit code 1 on drift or a defect.
