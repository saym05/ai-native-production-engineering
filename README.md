# Turaq

Long-term rentals in Kazakhstan that show the full monthly cost in tenge before you call anyone.

Course final project for AI-Native Production Engineering. The official brief is in [`presentation/source/final-project-requirements.md`](presentation/source/final-project-requirements.md).

## Problem

A rental listing usually shows rent only. Utilities, the deposit and the agent's commission come up later, on the phone or at the viewing, so two flats cannot be compared from their prices. Turaq is aimed first at students and newcomers to the city.

[Six of ten renters](docs/product/cusdev-synthesis.md) reported finding out about costs late. The team recorded 15 interviews. Eleven met the original two-city criteria and all 15 fit the later seven-city scope.

## Public pilot · 17 December 2026

[Open Turaq](https://turaq.com.kz/) · [Evidence and open PRs](docs/PROJECT-CHECKPOINT.md) · [Defense slides](presentation/final_presentation.pdf)

| Measure | Result | Evidence |
|---|---|---|
| External users | 19 of 20 confirmed at 18:43 Almaty time. Three had a viewing booking or active price alert. D7 is pending. | [Production snapshot](docs/product/pilot-2026-12-17.md) |
| Public HTTPS | HTTP redirected to HTTPS, SSL Labs grade A | [Test report](docs/infra/tls-proof.png) |
| Local load test | Protocol traffic met course limits through 10K. Mixed traffic passed at 1K and 5K. | [17 December report](docs/load-testing/REPORT.md) |

The VPS includes protected analytics and map search with a 0.5–10 km radius. These changes were still under review in [#174](https://github.com/saym05/ai-native-production-engineering/pull/174) and [#189](https://github.com/saym05/ai-native-production-engineering/pull/189) at the checkpoint. A checkout of `main` can differ from the site.

## Core feature

Search sorts and filters by rent plus known utilities. The move-in total adds the deposit and agent commission to the first month. A listing with unknown utilities is flagged as incomplete instead of being presented as cheap. The maths is pure code in [`backend/app/costs.py`](backend/app/costs.py).

It covers Almaty, Astana, Shymkent, Karaganda, Aktobe, Pavlodar and Kaskelen.

Around it: listing creation for owners, search by city, budget, rooms and distance, password recovery by e-mail, an optional AI advisor on a listing and over search results (off without an OpenAI key, never run against the real API), viewing slots with booking (no double booking), price-change alerts over Telegram, nearby places from OpenStreetMap, a viewing lifecycle with two-sided reviews, a deposit escrow that is a sandbox only (no money moves), and a price comparison with similar listings. The interface is in Russian, Kazakh and English (the Russian and Kazakh text still needs [native-speaker review](docs/product/localisation.md)), and a listing can be shared with its full monthly cost.

## Local Kubernetes architecture

```mermaid
flowchart LR
  U[Browser] -->|TLS| I[ingress-nginx]
  I -->|/| W[web: React build on nginx]
  I -->|/api| A[api: FastAPI]
  A --> B[PgBouncer]
  B --> P[(PostgreSQL)]
  A -->|timeout, retry, breaker| X[Nominatim, Overpass, Telegram]
  A -->|OTLP| O[Collector, Prometheus, Tempo, Loki, Grafana]
```

The API contract [`docs/specs/openapi.yaml`](docs/specs/openapi.yaml) is generated from the code, and the frontend client types are generated from the contract. CI fails if either drifts. Decisions are in [`docs/adr/`](docs/adr/), the data model in [`docs/specs/DATA_MODEL.md`](docs/specs/DATA_MODEL.md).

## Technology stack

| Layer | Tools |
|---|---|
| API | Python 3.12, FastAPI, SQLAlchemy 2, Alembic, psycopg 3, Argon2id, JWT |
| Database | PostgreSQL 17 |
| Web | React 19, TypeScript, Vite |
| Quality | pytest, mypy (strict), ruff, Vitest, Playwright, gitleaks, Trivy, k6 |
| Operations | Docker, Kubernetes (kind), OpenTelemetry, Grafana |
| Agents | Codex or Claude Code CLI driven by the orchestrator in [`orchestrator/`](orchestrator/) |

## Installation

You need Docker Desktop, [uv](https://docs.astral.sh/uv/) and Node.js 22 or newer.

```powershell
git clone https://github.com/saym05/ai-native-production-engineering.git
```

## Startup

On Windows, from the repository root:

```powershell
.\start-turaq.ps1
```

It starts PostgreSQL in Docker, applies migrations, and runs the API, the notification worker and the web app in the background. It also adds 70 demo listings across seven cities (`python -m app.demo_seed`); they are made up, the site says so once in a single line while they are on screen, and running it again adds nothing. `-NoSeed` skips them. If PowerShell blocks the script, run it with `powershell -ExecutionPolicy Bypass -File .\start-turaq.ps1`, which changes nothing permanently.

| What | Local URL |
|---|---|
| Web app | http://localhost:5173 |
| API documentation | http://localhost:8000/docs |
| Readiness | http://localhost:8000/readyz |

To try both sides, register two accounts on the sign-up page: one as a lister, one as a renter. There are no preset passwords.

```powershell
.\check-turaq.ps1
```

```powershell
.\stop-turaq.ps1
```

`check-turaq.ps1` changes nothing. `stop-turaq.ps1` stops the processes the start script launched and the `turaq-pg` container; the data is kept. Logs are in `.run/`.

## Environment configuration

The start script needs no `.env` file: it creates a random signing key in `.run/jwt.key`, which Git ignores. For Docker Compose, copy [`.env.example`](.env.example) to `.env`. The variables are prefixed `TURAQ_`. Never commit real values.

External services (geocoding, nearby places, Telegram) are called only when configured; set `TURAQ_EXTERNAL_APIS_ENABLED=false` to keep the app offline.

## Database setup

The start script does this for you. By hand:

```bash
docker run -d --name turaq-pg -e POSTGRES_USER=turaq -e POSTGRES_PASSWORD=turaq-local -e POSTGRES_DB=turaq -p 55432:5432 postgres:17-alpine
docker exec turaq-pg psql -U turaq -c "CREATE DATABASE turaq_test"
cd backend && uv run alembic upgrade head && uv run alembic check
```

The password above is for a local throwaway container. Migrations are forward only.

## Testing

Backend pytest migrates and truncates its database. Provision a disposable PostgreSQL database
named `turaq_test` and set `TURAQ_TEST_DATABASE_URL` explicitly in the test process. Use
`postgresql+psycopg`, role `turaq`, an explicit password (percent-encode reserved characters),
and `127.0.0.1` or `localhost` on port 5432, 55432 or 55433. The orchestrator uses its private
`turaq-sbx-pg:5432` service. Keep credentials out of source control and logs.

Leave `TURAQ_DATABASE_URL` unset in the test shell or set it to the identical URL. Remove
libpq routing overrides such as `PGHOST`, `PGSERVICE` and `PGDATABASE`. Use a separate
test-only instance with restricted credentials. Never forward a local test port to a shared
or production server. The PowerShell runner expects the database to be ready.

From `backend/`, run the guard tests offline with
`uv run pytest --noconftest -q tests/test_isolation.py`. Run the full backend suite with
`uv run pytest -q` only after configuring the disposable database.

```powershell
.\run-tests.ps1
```

It runs lint, type checks and tests for the backend, orchestrator and frontend, and prints a pass or fail table. Add `-E2E` for the browser tests while the app is running; the first time, run `npx playwright install chromium` in `frontend/`. The individual commands are in [`AGENTS.md`](AGENTS.md).

The product funnel report reads the local database (run in `backend/`):

```powershell
uv run python -m scripts.funnel_report
```

Load test smoke run:

```bash
k6 run -e TIER=1K -e BASE_URL=http://localhost:8000 load-testing/k6/protocol.js
```

## Docker

```bash
docker compose up -d --build
```

Starts PostgreSQL, migrations, the demo catalogue, the API on port 8000, a local mail catcher on http://localhost:8025 and Grafana on port 3000 (`admin`/`admin`, local only). Add `--profile web` for the whole application on http://localhost:8080, where nginx proxies `/api` to the API.

If another application owns port 8000, run `TURAQ_API_PORT=18000 docker compose --profile web up -d` from a POSIX shell. Keep the override for later Compose commands. The site stays at http://localhost:8080 and the direct API moves to http://localhost:18000/readyz. The frontend waits for database-backed readiness and refreshes the Compose DNS address after API replacement.

After building the local images, run `python3 scripts/ops/check_compose.py --exercise` to check registration, API restart, replacement and login in a unique disposable Compose project. Running without --exercise checks configuration only.


Password recovery links go to the mail catcher unless you name a real SMTP server in `.env` (see [`.env.example`](.env.example)). The start script above names no mail server, so it sends no mail. The winter hat on the logo is turned off with `VITE_HOLIDAY=0` when building the web image.

## Kubernetes

Needs kind, kubectl, helm and openssl. In Git Bash:

```bash
infra/kind/up.sh
```

This creates a local cluster with `turaq-dev` and `turaq-prod` namespaces, ingress, autoscaling, PgBouncer, daily database backups and the observability stack with alerts. Secrets are generated at run time. Add `127.0.0.1 dev.turaq.local app.turaq.local api.turaq.local` to the hosts file; certificates are self-signed. Details and captured evidence: [`docs/infra/README.md`](docs/infra/README.md), runbooks: [`docs/infra/RUNBOOKS.md`](docs/infra/RUNBOOKS.md). Backups stay on the same node as the database, so they do not protect against losing the machine.

## AI orchestrator

A pipeline that turns a request into a GitHub Issue, a branch, tests and a pull request, with budgets and a human approval gate. A dry run that spends nothing:

```bash
uv run --project orchestrator python -m orchestrator run --title Demo --driver fake
```

The [Codex phone workflow](docs/agents/PHONE.md) ran against GitHub. The Claude driver requires separate authentication. See [`docs/agents/ORCHESTRATOR.md`](docs/agents/ORCHESTRATOR.md).

## Telegram

There are two separate bots, because Telegram does not allow polling on a bot with a webhook.

1. Product notifications: set `TURAQ_TELEGRAM_BOT_TOKEN` and `TURAQ_TELEGRAM_WEBHOOK_SECRET`.
2. Phone-triggered feature delivery: follow [`docs/agents/PHONE.md`](docs/agents/PHONE.md).

The product bot confirmed account linking. Delivery after a real price drop remains unverified. See the [phone workflow and launch evidence](docs/PROJECT-CHECKPOINT.md).

## Monitoring

```bash
kubectl --context kind-turaq -n observability port-forward svc/lgtm 13000:3000
```

Then open http://localhost:13000 (`admin`/`admin`, local only). The Turaq dashboard shows rate, errors, duration and database pool usage. The local setup defaults to a mock phone service ([alerting](docs/infra/alerting.md)).

## Deployment

The public site runs on a VPS with Docker Compose and Caddy. The [Kubernetes deployment](docs/infra/README.md) was exercised locally. The [AWS Terraform configuration](infra/terraform/) passed validation. Managed deployment and automated production promotion remain unverified.

## Project limitations

- The [pilot](docs/product/pilot-2026-12-17.md) still needs one verified external participant and enough time to measure day-seven retention.
- Three feedback releases within 24 hours each and paid demand remain unverified.
- Local protocol p95 exceeded 2 seconds from 25K onward. VPS capacity is unknown.
- Demo listings are fictional. Manual screen-reader testing and native-speaker review remain open.

## Evidence

| Topic | Where |
|---|---|
| Product artifacts and their status | [`docs/product/README.md`](docs/product/README.md) |
| Specs and acceptance criteria | [`docs/specs/`](docs/specs/) |
| Browser end-to-end run | [`docs/evidence/`](docs/evidence/) |
| Screenshots and accessibility results | [`docs/evidence/ui/`](docs/evidence/ui/) |
| Design system and motion | [`DESIGN.md`](DESIGN.md), [`docs/product/motion.md`](docs/product/motion.md) |
| Growth loop and funnel | [`docs/product/GROWTH.md`](docs/product/GROWTH.md) |
| Backup drill, chaos drill, postmortem | [`docs/infra/`](docs/infra/) |
| Infrastructure output | [`docs/infra/evidence/`](docs/infra/evidence/) |
| Load test | [`docs/load-testing/REPORT.md`](docs/load-testing/REPORT.md) |
| Agent skills used | [`docs/agents/SKILLS_INVENTORY.md`](docs/agents/SKILLS_INVENTORY.md) |
| Current state | [`docs/PROJECT-CHECKPOINT.md`](docs/PROJECT-CHECKPOINT.md) |

## Presentation

Deck, infographics and speaker notes are in [`presentation/`](presentation/). See the [evidence register](presentation/audit/evidence-register.md) for sources and limits.

## Contributing

Every change starts from a labelled GitHub Issue, goes on a branch `<area>/<issue>-<slug>` and is merged through a pull request. Nothing is pushed to `main` directly. Commits after 17 December 2026, 23:59 do not count for grading.

No `.env` files, keys or tokens belong in Git. `git config core.hooksPath scripts/hooks` enables a pre-commit secret scan.

### Pull request traceability

1. Start with an Issue in this repository. Give it an accurate area or work-type label
   such as `backend`, `bug`, `ci-cd`, `product` or `documentation`. Include `phone-triggered`
   for phone requests. Triage-only labels do not qualify. The [validator](scripts/ci/pr_traceability.py)
   lists accepted work labels and rejects `duplicate`, `invalid` and `wontfix`.
2. Branch from the latest `origin/main` as `<area>/<issue>-<slug>`. Include `Refs #number`
   in the commit series. For a bug, reproduce it with a failing test before the fix.
3. Use the [PR template](.github/pull_request_template.md). Replace `Closes #number` with
   the actual Issue number on its own line, for example `Closes #157`. Repeat the line
   for each Issue resolved. Use `Refs` for additional context. Include verification results,
   risks and any checks you could not run. Keep secrets and private data out of evidence.
4. The **Labeled Issue reference** check runs on PR creation, updates, edits, reopening
   and readiness for review. A description edit retriggers it. After changing only an
   Issue label, rerun the job to refresh the result. A reviewer must confirm that the
   Issue and labels describe the work. Do not merge without approval.

Run the policy tests offline with `python3 -B -m unittest discover -s scripts/ci -v`.
The workflow reports a check. Making it a required merge condition is a separate
repository setting.
