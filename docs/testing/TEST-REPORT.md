# Turaq test report · 15 December 2026

[Issue #144](https://github.com/saym05/ai-native-production-engineering/issues/144) · [Pull request #145](https://github.com/saym05/ai-native-production-engineering/pull/145) · Windows, local PostgreSQL and Chromium

Both runs took place on 15 December 2026. The second run repeated the non-browser suites on a newer revision. Count each run separately.

| Run | Commit | PowerShell command | Passed | Failed | Skipped | Gates |
|---|---|---|---:|---:|---:|---|
| Baseline | [1636eca](https://github.com/saym05/ai-native-production-engineering/commit/1636eca5f0230c7ef24177ca59e658cae9f16c90) | `.\run-tests.ps1` | 280 | 0 | 0 reported | 7/7 |
| With Chromium | [a2c523a](https://github.com/saym05/ai-native-production-engineering/commit/a2c523a7828466684e58d2be0241369fc0f6a4b1) | `.\run-tests.ps1 -E2E` | 309 | 0 | 1 | 8/8 |

Both commands exited with code 0. The baseline omitted browser tests. The second run took 8 minutes 1 second, from 20:28:04 to 20:36:05 (UTC+05:00). Playwright reported 5.7 minutes for its browser suite.

| Suite | Baseline passes | Second run passes | Coverage |
|---|---:|---:|---|
| Backend pytest | 155 | 170 | The tested revision includes the password email tests from PR #142. |
| Orchestrator pytest | 72 | 72 | All passed. |
| Frontend Vitest | 53 | 53 | All 15 files passed. |
| Non-browser subtotal | 280 | 295 | All three suites passed on both revisions. |
| Playwright Chromium | Not run | 14 | One additional screenshot task skipped by design. |

Ruff, mypy (40 source files), ESLint and TypeScript passed. No test files, assertions, skip conditions or application code changed for this run.

## Browser coverage

- Search by full monthly cost, listing publication, booking and a competing renter trying a taken slot.
- Keyboard navigation, language persistence, narrow screens and responsive layout. Axe found zero serious or critical violations in 102 scans across 17 page states, three languages and two viewport sizes. These scans are part of one Playwright test.
- Shared links, conversion tracking, Do Not Track, two-sided reviews, sandbox deposit settlement and price insight.
- Password reset through the link received in local Mailpit, including rejection of a reused link. This run did not test delivery by an external mail provider.

The existing [screenshot generator](../../frontend/e2e/screenshots.spec.ts) requires `CAPTURE_UI=1` and writes presentation assets. The standard run left it unset. All 14 functional cases ran.

## Warnings and corrective action

- The first launch stopped at backend lint when the outer PowerShell logger resolved a relative output path inside `backend/`. Using an absolute path for `Tee-Object` fixed capture. The full script then ran from the beginning. No application test failed.
- Both runs emitted one pytest warning. Starlette's test client uses the deprecated AnyIO alias `anyio.abc.BlockingPortal`. Check for the switch to `anyio.from_thread.BlockingPortal` on the next dependency update.
- Node reported that `FORCE_COLOR` overrides `NO_COLOR`. This affects console formatting. Vitest also reported that jsdom setup accounted for 61% of tracked time. Test isolation stayed enabled.

## Evidence

[Terminal output for both runs](test-output.txt) · [Codex execution log](../agents/testing-agent-log.md)

The baseline evidence consists of excerpts from the recorded terminal session. No standalone baseline transcript or individual pytest and Vitest case lists were saved. The second run includes the complete saved gate capture and the names of all Playwright cases. The quiet test runners report suite totals, so the evidence supports counts rather than a case-by-case comparison across revisions.

[Service checks and tool versions](evidence/144-preflight.txt) · [Complete gate results and browser output](evidence/144-gates.txt) · [Accessibility scan counts](evidence/144-axe.txt)

The logs replace local checkout paths and the temporary container ID with placeholders. The scan counts come from the generated `frontend/e2e/artifacts/axe-results.json`. The preflight recorded HTTP 200 from Mailpit, API readiness and catalogue endpoints, an SMTP connection and PostgreSQL readiness.

## How to repeat the run

Use PowerShell from the repository root with Docker Desktop, Node, uv and the Chromium build for the locked Playwright release. The existing `turaq-pg` container exposes PostgreSQL on IPv4 loopback port 55432. Reserve `turaq_test` for pytest because its fixtures truncate tables. The browser API uses a different database. Use the repository's local development credentials through the environment. Keep credentials and reset links out of the evidence.

In the API terminal, use a fresh database name and unused ports. The example assumes uv is on PATH and `TURAQ_LOCAL_DB_BASE` contains the local SQLAlchemy connection URI up to port 55432, without the database name or trailing slash.

```powershell
docker exec turaq-pg pg_isready -U turaq -d turaq_test
docker exec turaq-pg createdb -U turaq turaq_e2e_144
docker run -d --rm --name turaq-mail-144 -p 127.0.0.1:1125:1025 -p 127.0.0.1:8125:8025 axllent/mailpit:v1.35.1
$env:TURAQ_DATABASE_URL = "$env:TURAQ_LOCAL_DB_BASE/turaq_e2e_144"
$env:TURAQ_EXTERNAL_APIS_ENABLED = 'false'
$env:TURAQ_JWT_SECRET = [guid]::NewGuid().ToString('N')
$env:TURAQ_SMTP_HOST = '127.0.0.1'
$env:TURAQ_SMTP_PORT = '1125'
$env:TURAQ_SMTP_SECURITY = 'none'
$env:TURAQ_PUBLIC_URL = 'http://localhost:4173'
Set-Location backend
uv run alembic upgrade head
uv run uvicorn app.main:app --host 127.0.0.1 --port 8103 --no-access-log
```

In a second terminal, verify readiness and run the full script. Playwright builds the frontend and serves it on port 4173. Keep that port free before starting.

```powershell
Invoke-RestMethod http://127.0.0.1:8103/readyz
Invoke-RestMethod http://127.0.0.1:8103/api/v1/listings
Invoke-RestMethod http://127.0.0.1:8125/api/v1/info
$env:TURAQ_API_PROXY_TARGET = 'http://127.0.0.1:8103'
$env:MAILPIT_URL = 'http://127.0.0.1:8125'
$env:TURAQ_DATABASE_URL = "$env:TURAQ_LOCAL_DB_BASE/turaq_test"
$env:TURAQ_EXTERNAL_APIS_ENABLED = 'false'
$log = Join-Path $PWD '.run/gates144.txt'
.\run-tests.ps1 -E2E 2>&1 | Tee-Object -FilePath $log
```

After the run, stop the isolated API and the `turaq-mail-144` container. Remove only the disposable database created for this run.
