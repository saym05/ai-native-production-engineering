# Turaq: development summary

Part 2 of the rubric, 40%. State of main on 2026-12-12. Not part of the 7 minute talk.

## Application architecture

![Application architecture](assets/diagrams/app.png)

React 19 web app in Russian, Kazakh and English; FastAPI; PostgreSQL 17 behind PgBouncer. No cache or message broker. Price alerts go into an outbox table that a separate worker process delivers. The product has no AI feature.

## The four pillars

| Pillar | What is in the repository |
|---|---|
| Specification | PRD, architecture, data model, acceptance criteria, OpenAPI 3.1; typed web client generated from the contract; CI fails on drift |
| Context | `AGENTS.md` with folder boundaries, commands and rules; 4 ADRs |
| Loop | Lint, strict types, tests, E2E, gitleaks, Semgrep, Trivy, complexity ceiling; the orchestrator adds budget and retry limits |
| Graph | A deterministic state graph in `orchestrator/` (below) |

## How the repository was actually built

Interactive Claude Code sessions, each following labelled Issue, branch, proof, pull request. The orchestrator did not build it. 39 Issues, all labelled; 35 merged pull requests, each naming an Issue. All 101 commits on main come from one GitHub account.

| Tests on main | Count |
|---|---|
| Backend | 66 |
| Orchestrator | 60 |
| Web unit | 24 |
| Browser end to end | 7 |

## Orchestrator

![Orchestrator graph](assets/diagrams/agent.png)

| Guarantee | State |
|---|---|
| Durable run state and trace | JSON per run in `docs/agents/runs/`; 1 real run |
| Budgets | 3 USD per run, per-node turn and cost caps, at most 2 QA retries |
| Isolation | Own git worktree and branch; never pushes to main. It is not a sandbox: open High risk in the security audit |
| Deploy step | Opens a pull request only. Nothing is deployed. QA runs lint, types, tests, migration and contract checks, but no browser tests |
| Cost per feature | No figure: no run has completed |

The one real run (2026-12-11, issue #35) stopped at intake because the headless login had expired: 0.00 USD, no branch, no pull request.

## Phone to DEV

A Telegram bot puts a text or voice message into the orchestrator (voice through Whisper when a speech key is set). It is tested against fakes only. There is no bot token, no DEV domain, no run log, no `phone-triggered` result and no chat screenshot. This requirement is not met.

Production alerts reach a mock phone service in a drill (110 s). The on-call helper is read-only and rule-based: it collects logs, metrics, traces and rollout history. It does not read Git commits. No language model has been run in it.

## External APIs

| API | Used for | Protection |
|---|---|---|
| Nominatim | Address to coordinates | 4 to 8 s timeouts, 3 attempts with jitter, breaker after 5 failures for 30 s |
| Overpass | Nearby places | Same client |
| Telegram Bot API | Notifications to renters and listers | Same client; webhook secret check; idempotency key per notification; English text only |

Tests use fixtures and fakes. No live call is recorded.

## Skills

12 open-source skills with a source URL and recorded use, plus 3 custom ones: `turaq-cost-invariants`, `openapi-drift-auditor`, `otel-incident-triage`. List and evidence: `docs/agents/SKILLS_INVENTORY.md`.

## Load testing

Little's Law turns target users into virtual users (10% of users in the peak hour, 300 s session). Personas 60/25/10/5. One run per tier on one laptop that also ran the cluster.

| Target users | 1K | 5K | 10K | 25K | 50K | 75K | 100K |
|---|---|---|---|---|---|---|---|
| Virtual users | 8 | 42 | 83 | 208 | 417 | 625 | 833 |
| Requests per second | 6.1 | 28.9 | 58.0 | 107.9 | 96.4 | 89.4 | 84.4 |
| p95, ms | 55 | 58 | 65 | 1,555 | 5,119 | 8,061 | 11,103 |
| Errors, % | 0.00 | 0.07 | 0.02 | 0.04 | 0.02 | 0.03 | 0.74 |
| Verdict (p95 up to 2 s) | pass | pass | pass | pass once in 3 | fail | fail | fail |

| Bottleneck found by the tests | Fix | Errors before and after |
|---|---|---|
| Password hashing used 64 MiB per request | Smaller Argon2 parameters, 2 hashes at a time | 5K: 79.54% to 0.00% |
| Geo search loaded all rows | Filter and sort in SQL | 10K: 13.71% to 5.45% |
| Memory arenas per thread | `MALLOC_ARENA_MAX=2` | 10K: 5.45% to 0.00% |
| Database connections exhausted | PgBouncer in transaction mode | 25K: 36.14% to 0.05% |
| Too many requests in flight | Admission limit per process | 50K: 77.38% to 0.31% |

Browser users ran at the 5K tier only (2 Chromium users): LCP p95 896 ms, INP p95 56 ms, CLS 0.085, 56 of 56 checks.

## Security

One AI-run audit (issue #66): 9 findings fixed at once (3 High, 6 Medium), then 9 more the same day. Open: 1 High (the orchestrator is not a sandbox); a few Medium and Low items partly fixed or accepted. No subagent probes every pull request.
