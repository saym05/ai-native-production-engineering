# Turaq: development summary

Part 2 of the rubric, 40%. State on 2026-12-17. Not part of the 7 minute talk.

## Application architecture

![Application architecture](assets/diagrams/app.png)

React 19 web app in Russian, Kazakh and English; FastAPI; PostgreSQL 17 behind PgBouncer. No cache or message broker. Price alerts go into an outbox table that a separate worker process delivers. One optional AI feature: a rental advisor on a listing, off until an OpenAI key is set.

## The four pillars

| Pillar | What is in the repository |
|---|---|
| Specification | PRD, architecture, data model, acceptance criteria, OpenAPI 3.1; typed web client generated from the contract; CI fails on drift |
| Context | `AGENTS.md` with folder boundaries, commands and rules; 4 ADRs |
| Loop | Lint, strict types, tests, E2E, gitleaks, Semgrep, Trivy, complexity ceiling; the orchestrator adds budget and retry limits |
| Graph | A deterministic state graph in `orchestrator/` (below) |

## How the repository was actually built

Interactive Claude Code sessions, each following labelled Issue, branch, proof, pull request. The orchestrator did not build it. 88 Issues, all labelled; more than 80 merged pull requests, each naming an Issue. Three GitHub accounts have commits on main; most come from one.

| Tests | Count |
|---|---|
| Backend (includes 12 golden cases for the AI advisor, run with a stubbed model) | 259 |
| Orchestrator | 88 |
| Web unit | 55 |
| Browser end to end | 14 |
| On-call helper | 12 |

## Orchestrator

![Orchestrator graph](assets/diagrams/agent.png)

| Guarantee | State |
|---|---|
| Durable run state and trace | JSON per run in `docs/agents/runs/`; 1 real run |
| Budgets | 3 USD per run, per-node turn and cost caps, at most 2 QA retries |
| Isolation | Model calls and QA run in a container: no capabilities, read-only filesystem, only the worktree mounted, no network except the Anthropic API for model calls. Escape attempts were blocked (`docs/security/evidence/sandbox-check.json`) |
| Deploy and promote | DEV rollout with migration, smoke check and automatic rollback, then a pull request. PROD promotion of the same images after human approval. Drilled by hand on the local cluster: 64 s rollout, broken commit rolled back. PROD promotion tested with fakes only |
| Cost per feature | No figure: no run has completed |

The one real run (2026-12-11, issue #35, before the sandbox) stopped at intake because the headless login had expired: 0.00 USD, no branch, no pull request. No model has run through the current version.

## Phone to DEV

A Telegram bot puts a text or voice message into the orchestrator (voice through Whisper when a speech key is set), reports each stage, returns the Issue, pull request, tests, cost and DEV address, and accepts `/approve`. It is tested against fakes only. There is no bot token, no public DEV domain, no run log, no `phone-triggered` result and no chat screenshot. This requirement is not met.

Alerts reach a mock phone service in a drill (110 s). The on-call helper is read-only and rule-based: logs, metrics, traces, rollouts, and the commit and changed files recorded at deploy; its message names the suspected cause, the failing endpoint and that commit. No language model has been run in it.

## External APIs

| API | Used for | Protection |
|---|---|---|
| Nominatim | Address to coordinates | 4 to 8 s timeouts, 3 attempts with jitter, breaker after 5 failures for 30 s |
| Overpass | Nearby places | Same client |
| Telegram Bot API | Notifications to renters and listers | Same client; webhook secret check; idempotency key per notification; English text only |
| Google OAuth 2.0 | Sign-in (code flow with PKCE, verified ID token) | Same client; shown only when a client id is configured |
| SMTP (any provider) | Password recovery mail | 10 s timeout, retries, breaker; address never logged |
| OpenAI Responses API | Rental advisor | Same client, 20 s timeout, 2 attempts; login, hourly quota, daily USD ceiling; off without a key |

Four providers: OpenStreetMap, Telegram, Google, OpenAI. Tests use fixtures and fakes. Live on 2026-12-13: Nominatim answered; Overpass returned 502 and the app degraded. Telegram, Google and OpenAI have never run live; recovery mail has only reached a local test inbox.

## Skills

12 open-source skills with a source URL and recorded use, plus 3 custom ones: `turaq-cost-invariants`, `openapi-drift-auditor`, `otel-incident-triage`. List and evidence: `docs/agents/SKILLS_INVENTORY.md`.

## Load testing

Little's Law turns target users into virtual users (10% of users in the peak hour, 300 s session). Personas 60/25/10/5. Run on 17 December on current code, one run per tier on one laptop that also ran the cluster.

| Target users | 1K | 5K | 10K | 25K | 50K | 75K | 100K |
|---|---|---|---|---|---|---|---|
| Virtual users | 8 | 42 | 83 | 208 | 417 | 625 | 833 |
| Requests per second | 6.1 | 29.4 | 57.8 | 92.8 | 76.4 | 58.2 | 78.5 |
| p95, ms | 60 | 77 | 92 | 2,496 | 6,924 | 11,725 | 11,103 |
| Errors, % | 0.00 | 0.00 | 0.02 | 0.05 | 0.02 | 2.47 | 2.22 |
| Verdict (p95 up to 2 s) | pass | pass | pass | fail | fail | fail | fail |

| Bottleneck found by the 12 December tests | Fix | Errors before and after |
|---|---|---|
| Password hashing used 64 MiB per request | Smaller Argon2 parameters, 2 hashes at a time | 5K: 79.54% to 0.00% |
| Geo search loaded all rows | Filter and sort in SQL | 10K: 13.71% to 5.45% |
| Memory arenas per thread | `MALLOC_ARENA_MAX=2` | 10K: 5.45% to 0.00% |
| Database connections exhausted | PgBouncer in transaction mode | 25K: 36.14% to 0.05% |
| Too many requests in flight | Admission limit per process | 50K: 77.38% to 0.31% |

The same tiers with 2 Chromium users on the same laptop: 1K and 5K pass (at 5K LCP avg 1.04 s, INP avg 76 ms, 22 of 22 checks, 11 page journeys), 10K and above fail.

## Security

One AI-run audit (issue #66): 9 findings fixed at once (3 High, 6 Medium), then 9 more the same day. Its open High finding, the unsandboxed orchestrator, is closed for model calls and QA since 2026-12-13 with a Medium residual risk. A few Medium and Low items are partly fixed or accepted. No subagent probes every pull request.
