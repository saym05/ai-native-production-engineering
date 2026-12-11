# Requirements Matrix

Source: `presentation/source/final-project-requirements.md` (copy of the official file, read in full).
Status of every row: **NOT VERIFIED** because the project repository has not been provided yet. Repo path, Issue/PR and "missing evidence" columns are filled when it arrives.
Slide numbers refer to `presentation-structure.md`.

## A. Defense and submission rules

| ID | Official requirement | Slide / file | Status |
|---|---|---|---|
| D1 | 10 min total: 7 min presentation + 3 min individual Q&A | all; `professor-questions.md` | NOT VERIFIED (timing not rehearsed) |
| D2 | Section order: Product, then Architecture + AI dev process, then ONE feature demo, then Infra diagram + load tests | S1-3, S4-6, S7, S8-9 | plan complies |
| D3 | Demo only 1 feature, no login / CRUD | S7, `demo-script.md` | NOT VERIFIED |
| D4 | Public GitHub repo, link in `.txt` on Moodle (not in comments) | submission | NOT VERIFIED |
| D5 | Deadline 17 Dec 23:59; later commits do not count | submission | NOT VERIFIED |
| D6 | Every change via properly labeled GitHub Issue; PRs say `Closes #n` | audit | PARTIALLY VERIFIED: labels created, Issues #1 and #2 opened 2026-12-11; app history not yet available |
| D7 | Zero `.env` or secrets in tree and history (gitleaks) | audit | NOT VERIFIED |
| D8 | `presentation/final_presentation.pdf`, `product-info.md`, `dev-info.md`, `infra-info.md`, each infographic max 3 pages, not shown in defense | `presentation/` | PARTIALLY VERIFIED: files exist (2 pages each), content waits on project evidence |

## B. Part 1 Product (30%)

| ID | Requirement | Slide / file | Status |
|---|---|---|---|
| P1 | Track A (TrustMRR) or Track B (1M+ app) chosen, not a blind clone | S2, product-info | NOT VERIFIED |
| P2 | gstack: office-hours, plan-ceo-review, plan-design-review, plan-eng-review outputs in `docs/product/`, plus what was cut | S3, product-info | NOT VERIFIED |
| P3 | >=15 real ICP Mom Test interviews: script, log, synthesis | S3, product-info | NOT VERIFIED |
| P4 | >=3 AI-era validation methods (anti-wrapper, fake door, concierge, pain mining 100+, outreach, LOIs) | S3, product-info | NOT VERIFIED |
| P5 | Benchmark 3 competitors + kill/pivot criteria | S2, product-info | NOT VERIFIED |
| P6 | V1 walking skeleton in 7 days, features trace to pains | product-info | NOT VERIFIED |
| P7 | >=20 external users (or 5 pilot teams), UTM-to-Day-7 funnel | S3 | NOT VERIFIED |
| P8 | `unit-economics.md` at 1K/10K/100K, one growth loop | product-info | NOT VERIFIED |
| P9 | >=3 iteration cycles, feedback to ship <24h, public `CHANGELOG.md` | S3, product-info | NOT VERIFIED |

## C. Part 2 Development (40%)

| ID | Requirement | Slide / file | Status |
|---|---|---|---|
| V1 | `docs/specs/` PRD, ARCHITECTURE, DATA_MODEL; OpenAPI 3.1 as source of truth, CI fails on drift | S4, dev-info | NOT VERIFIED |
| V2 | AGENTS.md / CLAUDE.md, ADRs | S5, dev-info | NOT VERIFIED |
| V3 | Loop engineering with hard token/iteration budget | S5 | NOT VERIFIED |
| V4 | >=10 GitHub skills with `SKILLS_INVENTORY.md` and usage evidence | S6, dev-info | NOT VERIFIED |
| V5 | 2-3 custom skills in `.agents/skills/` or `.claude/skills/` | S6, dev-info | NOT VERIFIED |
| V6 | Managed state-persisted orchestrator; nodes, conditional edges, retries, run logs, cost, isolated branch, no push to main | S5 | NOT VERIFIED |
| V7 | Evidence-rich PRs (Issue, spec diff, tests, E2E, security summary) | S6, dev-info | NOT VERIFIED |
| V8 | Phone text/voice to Issue to PM to Dev to QA to DEV URL; keep run logs, `phone-triggered` Issue, merged PR, phone screenshots in `dev-info.md` | S6, dev-info | NOT VERIFIED |
| V9 | Prod outage / SLO phone alert + read-only AI On-Call Responder | S8, infra-info | NOT VERIFIED |
| V10 | >=3 real external APIs, timeouts, backoff+jitter, circuit breakers, webhook signatures, mocks in CI | S4, S6, dev-info | NOT VERIFIED |
| V11 | Load sim suite (browser + protocol), 7 tiers, personas, Little's Law, no `/health` benchmarking | S9 | NOT VERIFIED |
| V12 | `docs/load-testing/REPORT.md` all 7 tiers, OTel screenshots, bottleneck log with before/after | S9, infra-info | NOT VERIFIED |
| V13 | Advanced (optional): zero-drift gates, red-team QA subagent, TDD bug loop, $/feature FinOps, anti-slop gates, evals | dev-info | NOT VERIFIED. Include only if verified |

## D. Part 3 Infrastructure (30%)

| ID | Requirement | Slide / file | Status |
|---|---|---|---|
| I1 | Real `.kz` domain; app/api/dev/obs subdomains; SPF/DKIM/DMARC if email | S8, infra-info | NOT VERIFIED |
| I2 | TLS on all subdomains, HSTS, SSL Labs A/A+ (`tls-proof.png`) | infra-info | NOT VERIFIED |
| I3 | Ingress/reverse proxy: host routing, rate limits, security headers, compression | S8 | NOT VERIFIED |
| I4 | Registry + Kubernetes (ECR+EKS or equivalent); hardened Dockerfile; Trivy/Grype; dev/prod split; 3 probes; requests/limits; HPA; PDB | S8, infra-info | NOT VERIFIED |
| I5 | OpenTelemetry traces + metrics + logs; trace_id through proxy-API-DB-queue-external; JSON logs, no PII; RED/USE dashboards; SLO alerts to phone | S8, infra-info | NOT VERIFIED |
| I6 | IaC in `infra/`, remote state, plan on PRs | S8 | NOT VERIFIED |
| I7 | CI/CD with rolling/canary and auto-rollback | infra-info | NOT VERIFIED |
| I8 | Managed Postgres + pooling; Redis/queue; daily backups + restore drill; forward-only migrations | S8 | NOT VERIFIED |
| I9 | No secrets in Git; secrets manager; GitHub OIDC | infra-info | NOT VERIFIED |
| I10 | Chaos: >=2 failures, alert <2 min, AI diagnostic accurate; 1 postmortem; runbooks for 5 failure modes | infra-info | NOT VERIFIED |
| I11 | WAF/DDoS, billing alerts, `finops.md` idle vs peak cost | infra-info | NOT VERIFIED |

## E. Notes on the brief itself

1. Per-slide durations in the brief sum to exactly 420 s (7:00) with no buffer, but the brief also asks for a 6:40-6:50 rehearsal target. Proposed durations in `presentation-structure.md` sum to 400 s.
2. Perplexity MCP is not installed (see `skills-usage.md`).
3. Official rubric asks for "ECR+EKS or equivalent", so S8 must name the real platform from the repo, not AWS by default.
