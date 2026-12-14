# Independent requirements audit

Written by a separate AI reviewer on 2026-12-12 against `main` at 3747902. Not an instructor grade. The report below is as delivered; the current status per requirement is in [requirements-matrix.md](requirements-matrix.md).

## Done since this audit

| Finding | Now |
|---|---|
| Daily spend cap never triggered | Fixed, #78 / PR #79 |
| Orchestrator QA skipped contract and migration checks; three pods had no startup probe; stale docs | Fixed, #80 / PR #81 |
| Dynamic pricing and review/escrow state machine absent | Price comparison, viewing lifecycle, two-sided reviews and a sandbox escrow (no money), #77 / PR #83 |
| No queue or worker | Outbox worker (no broker), #48 / PR #84 |
| Browser users only at 5K; no DB connections figure or before/after graph | Run at all tiers but contaminated by the generator, #82 / PR #86 |
| False statements (no voice input, on-call reads commits, stale base branch) | Corrected, #85 |

Still open: everything that needs people, accounts or money, plus the deploy pipeline with automatic rollback, secrets manager, managed database, red-team job on pull requests, cost-per-feature log and a clean high-tier load run.

---

# Independent audit: Turaq against final-project-requirements.md

Date 2026-12-12. main at 3747902 (the team's matrix was checked at 41e009f, older). Read-only: nothing in the repository was changed.
Statuses: VERIFIED / PARTIAL / MISSING (nothing meets it, an agent could build it) / HUMAN (needs money, accounts, people or credentials).
Not an official grade. Row IDs follow presentation/audit/requirements-matrix.md so they can be compared.
Secret check: .gitleaks.toml allowlists only .env.example; `git log --all -G` for JWTs finds nothing.
Not run: pytest, E2E, load tests, docker, terraform. CI on main for 3747902 shows ci, e2e, secret-scan green. Only the cost-invariants self-test was run (PASS).

## Counts (rows)

| Category | Rows | VERIFIED | PARTIAL | MISSING | HUMAN |
|---|---|---|---|---|---|
| Defense and submission rules | 8 | 4 | 0 | 0 | 4 |
| Product (30%) | 13 | 3 | 6 | 0 | 4 |
| Development (40%) | 25 | 7 | 15 | 2 | 1 |
| Infrastructure (30%) | 25 | 7 | 11 | 2 | 5 |
| Deliverables checklist (overlaps the rows above) | 11 | 5 | 5 | 0 | 1 |

## Serious risks first (all need a human)
- Team: brief forbids solo projects and asks each member to commit. `git shortlog` shows one GitHub account (two emails). Individual Q&A depends on this.
- Repository is PRIVATE (`gh repo view`). A public URL in a .txt on Moodle is mandatory.
- 0 interviews, 0 users, 0 iteration cycles, no .kz domain, no cloud, no phone run.

## Defect found (not in any project document)
The daily spend cap is inoperative. `orchestrator/telegram_bot.py:118` sums `runs_dir.glob("*/state.json")`, but `orchestrator/state.py` RunStore writes `docs/agents/runs/<run_id>.json`. `spent_today` is therefore always 0. `tests/test_audit_regressions.py:128-137` builds the wrong layout, so it passes. `docs/security/AUDIT.md:113` marks R2 "Fixed". Agent-closable, small (failing test first).

## Rules
| ID | Status | Issue / PR | Evidence opened | Missing |
|---|---|---|---|---|
| R1 7 minutes | HUMAN | #26 / #70 | team-speaking-plan.md (matrix), deck timings | rehearsal |
| R2 order | VERIFIED | #26 / #70 | final_presentation.pdf, 9 slides in Part A order (timings on slides) | - |
| R3 one feature demo | VERIFIED | #14, #26 / #39, #70 | deck slide 7 | - |
| R4 four members | HUMAN | - | git shortlog | real members and commits |
| R5 public repo | HUMAN | #50 (closed) / #65 | gh | visibility change by owner |
| R6 Moodle txt | HUMAN | - | - | manual |
| R7 no secrets | VERIFIED | #49 / #67 | secret-scan.yml (full history, green); only .env.example tracked; no JWTs or local user paths in HEAD | - |
| R8 labelled Issues | VERIFIED | all / all merged | gh: every listed Issue labelled; every merged PR cites one | one direct initial commit 5824666; 9 of 76 non-merge commits cite no number (they sit inside PRs that do) |

## Product
| ID | Status | Issue / PR | Evidence | Missing | Agent can close now? |
|---|---|---|---|---|---|
| P1 Airbnb row core | PARTIAL | #14, #35 / #31 | routers/listings.py (bbox + haversine in SQL: real), models.py partial unique index + bookings.py (real double-booking guard, on viewing slots), test_concurrency.py (pool exhaustion, not a booking race) | Dynamic pricing: none (price-drop alerts are not pricing). Escrow/review state machine: none (BookingStatus is confirmed/cancelled). Calendar is for viewings, not stay/lease availability. 2 of 4 named items | Yes. Largest product gap |
| P2 gstack reviews | PARTIAL | #8 / #28 | docs/product/{office-hours,ceo,design,eng}-review.md | "Before writing code" is not shown: review commit 65e1ad6 is 57 seconds before the whole backend commit e8af387 (PR #31), so the code was written in parallel. Run by an agent, no founder answered | No (history) |
| P3 15 interviews | HUMAN | #9 / #32 | cusdev-log.md: 0 | everything | No |
| P4 script/log/synthesis | PARTIAL | #9 / #32 | script ready; log empty | content | No |
| P5 3 demand proofs | PARTIAL | #8, #45 / #28, #53, #72 | anti-wrapper.md (1 of 3); pain-mining.md 0/100; public-signals.md says it does not count | 2 methods | Mostly no. Pain mining only if a source permitting collection is found |
| P6 3 competitors | PARTIAL | #8, #45 / #28, #53 | competitors.md | Unknown cells | Partly, from public pages that allow it |
| P7 kill criteria | VERIFIED | #8 / #28 | kill-criteria.md | - | - |
| P8 V1 to real users | HUMAN | - | none | live deployment, users | No |
| P9 20 users | HUMAN | - | none | users | No |
| P10 funnel | VERIFIED | #46 / #58 | app/funnel.py, schemas.py:188-205 (first_visit, signup, booking, return_d7), frontend/src/funnel.ts | no data (counted in P9) | - |
| P11 unit economics | PARTIAL | #45 / #53 | unit-economics.md is mostly TODO at 1K/10K/100K | costs, gross margin, CAC payback | Yes for cost side (finops.md prices + load data, labelled estimates). ARPU/CAC: no |
| P12 growth loop | VERIFIED | #46 / #58 | ShareButton.tsx, funnel | unused | - |
| P13 3 cycles < 24 h | HUMAN | - | CHANGELOG.md has only Unreleased; no feedback | users | No |

## Development
| ID | Status | Issue / PR | Evidence | Missing | Agent can close now? |
|---|---|---|---|---|---|
| V1 specs | VERIFIED | #11 / #30 | docs/specs/ | - | - |
| V2 OpenAPI 3.1 | VERIFIED | #11, #13 / #29, #31 | ci.yml drift gates, generated schema.d.ts | contract is code-generated, not design-first | - |
| V3 context | VERIFIED | #12 / #34 | AGENTS.md, docs/adr/ | - | - |
| V4 bounded loop | PARTIAL | #21 / #40 | orchestrator/config.py budgets | never completed a real run; repo built in interactive sessions | run needs a claude login |
| V5 10 GitHub skills | VERIFIED (thin) | #22, #49 / #28, #40, #57, #67 | SKILLS_INVENTORY.md; 5 source repos exist, MIT, public. See skills note below | margin of 0-2 | Yes: add margin with real runs |
| V6 custom skills | VERIFIED | #22 / #40 | 3 SKILL.md with triggers, steps, checklist, script; self-test PASS | - | - |
| V7 orchestrator | PARTIAL | #21 / #40 | graph.py: all nodes and edges of the brief's diagram, worktree, auto labelled Issue, never merges | DeployDev only opens a PR; deploy_prod records approval only; no sandbox (High, AUDIT R1); ORCHESTRATOR.md still says base `feat/13-backend` (config.py:16 is `main`) | Yes (kind dev deploy, container sandbox, docs) |
| V8 run state, tokens, cost | PARTIAL | #21 / #40 | state.py; the only run JSON escalated at intake, 0 tokens, expired login | a completed run | login is HUMAN |
| V9 evidence-rich PRs | PARTIAL | #21 / #40 | graph.py pr_body: spec diff, test line, gitleaks, cost | no E2E screenshots/traces | Yes |
| V10 phone to DEV | PARTIAL | #23 / #40 | telegram_bot.py: text AND Whisper voice coded and tested with fakes | never run; no token, no DEV URL; QA node runs ruff+mypy+pytest (+frontend unit/build) but no E2E, contract drift or alembic check | QA and local deploy: yes. Token/domain: no |
| V11 phone run evidence | HUMAN | #23 / - | no `phone-triggered` run, PR or screenshots; dev-info.md says so | the run | No |
| V12 phone alerts | PARTIAL | #25 / #60 | alerts.yaml, alert-drill.txt (mock phone, 110 s) | real phone | token is HUMAN |
| V13 AI on-call | PARTIAL | #25 / #60 | responder.py (read-only; optional LLM call never run), rollouts listed | no recent commit diff (no git use in responder) | commit diff: yes. LLM run: key |
| V14 3 external APIs | PARTIAL | #16 / #31 | integrations/: Nominatim, Overpass, Telegram, all via ResilientClient; UI reaches all | no live run recorded; two are OpenStreetMap services; geocoding fires only when coordinates are omitted, so "central" is arguable. A stricter grader may count 2 | Yes: record a live call to the keyless OSM APIs; Telegram needs a token |
| V15 resilience | VERIFIED | #16 / #31 | resilience.py, test_resilience.py, webhook secret, outbox idempotency key | sendMessage retry can duplicate | - |
| V16 deterministic mocks | VERIFIED | #16, #17 / #31, #39 | tests/fixtures, MockTransport | - | - |
| V17 7 tiers | PARTIAL | #24 / #33, #56, #69 | REPORT.md, results/final-2026-12-12 (all 7), no /healthz load | local kind, not a deployed system; p95 fails from 50K; one run per tier | Cloud: no |
| V18 user simulation | PARTIAL | #24 / #33, #69 | protocol.js, browser.js, personas 60/25/10/5, Little's Law | browser users only at 5K (brief mandates hybrid at 25K-100K); browser journey is search and open (no login or booking); arrival rate not a direct knob | Yes |
| V19 report columns | PARTIAL | #24 / #56, #69 | REPORT.md | no DB connections column, Web Vitals one tier, cost only "0 spent" | Yes |
| V20 bottleneck log, graphs | PARTIAL | #24, #48, #54 / #55, #59, #68, #74 | 5+ fixes with before/after tables | no before/after graphs; one Grafana image, from the older run set | Yes |
| V21 zero-drift gates | PARTIAL | #10 / #29 | OpenAPI, types, alembic check enforced | nothing checks ACCEPTANCE.md against tests; branch protection unavailable | Yes |
| V22 red-team per PR | MISSING | #49 / - | no job or node; one manual audit (AUDIT.md) | the subagent | deterministic probe suite: yes; LLM subagent in CI: key |
| V23 bug to failing test | PARTIAL | #41, #51, #54 / #43, #52, #55 | regression tests; AUDIT cites red commit 5d34e0f | orchestrator prompts do not require or verify a red test first | Yes |
| V24 FinOps $/feature | MISSING | #49 / - | cost fields in state.py only | dashboard, log | script yes; real figures need runs |
| V25 quality gates | PARTIAL | #10 / #29 | ruff C90=10, mypy strict, Semgrep, gitleaks | no dead-code tool; no complexity ceiling in frontend eslint | Yes |

Skills note (rule used: each SKILL.md from GitHub counts once, gstack sub-skills separately because the brief names "gstack skills"; vendor/built-in skills excluded). Artifact-backed: gstack office-hours, ceo, design, eng, cso, review; ui-ux-pro-max; a11y-audit; ux-writing (9). design-review on the deck has a log section, self-review (10). humanizer and design-taste-frontend rest on self-written usage tables (2 weak). 6 of 12 come from one repo, and none is vendored or pinned in this repo, so "installed and configured" is not reproducible from a clone.

## Infrastructure
| ID | Status | Issue / PR | Evidence | Missing | Agent can close now? |
|---|---|---|---|---|---|
| I1 .kz domain | HUMAN | - | none | purchase | No |
| I2 public TLS A/A+ | HUMAN | - | self-signed; no tls-proof.png | domain | No |
| I3 redirect, HSTS | PARTIAL | #19 / #44 | ingress-nginx-values.yaml, ingress-curl.txt | public cert, renewal proof | No |
| I4 ingress policy | VERIFIED | #19 / #44 | base/ingress.yaml, overlays (prod app. and api. hosts, dev host), ingress-curl.txt: limits, body caps, headers, gzip | .local stand-in names | - |
| I5 ECR+EKS or equivalent | HUMAN | #48 / #61 | terraform/aws never applied; kind is not on the approved list | account, money | No |
| I6 hardened images | VERIFIED | #18 / #44 | multi-stage, digest-pinned, non-root checked in containers.yml | - | - |
| I7 image scanning | VERIFIED | #18 / #44 | containers.yml blocks fixable CRITICAL (api, web, pgbouncer) | migrate image not scanned | - |
| I8 K8s standards | PARTIAL | #19 / #44 | HPA, PDB, dev/prod, limits | no startupProbe on alertmanager, oncall, mock-telegram ("every service") | Yes, trivial |
| I9 OTel stack | VERIFIED | #20 / #44 | telemetry.py, lgtm, otel-trace.txt | traces now sampled at 10% | - |
| I10 end-to-end trace_id | PARTIAL | #20 / #44 | ingress to API to SQL | no external-call span captured; no queue | Yes |
| I11 JSON logs with user_id | PARTIAL | #20, #41 / #43, #44 | JsonFormatter supports user_id; nothing sets it (grep main.py, security.py) | user_id | Yes, trivial |
| I12 RED and USE | PARTIAL | #20, #25 / #44, #60 | turaq-red.json: RED plus DB pool and in-flight | CPU/memory/node USE | Yes |
| I13 SLO alerts to phone + responder | PARTIAL | #25 / #60 | 4 rules | mock phone; 5xx rule waits 2 min and p95 5 min, over the "< 2 min" drill target; readiness outage not covered | rules: yes; phone: token |
| I14 IaC | PARTIAL | #48 / #61 | terraform, S3 backend with lockfile | no plan on PR (validate only), never applied, no DNS/TLS as code | real plan needs account |
| I15 zero-downtime CI/CD, auto rollback | MISSING | - | rolling update only; "rollout undo" appears only as human advice | deploy pipeline, rollback | Yes, on kind (in Actions) |
| I16 managed PG + pooling | PARTIAL | #48 / #59 | PgBouncer | single in-cluster pod; no CloudNativePG | Yes: CloudNativePG operator on kind |
| I17 Redis/async queue | MISSING | #48 / - | DB outbox + BackgroundTasks; no worker | queue | Yes |
| I18 backups, restore | PARTIAL | #48 / #59 | backup.yaml daily 21:00 in dev and prod; restore drill doc | backups stay on the node | partly (second store in-cluster) |
| I19 migration job | VERIFIED | #19 / #44 | migrate-job.yaml, alembic check | - | - |
| I20 secrets manager | PARTIAL | #48 / #61 | no secrets in Git/images; rotation script | no Sealed Secrets/ESO/Vault | Yes (Sealed Secrets on kind) |
| I21 GitHub OIDC | HUMAN | #48 / #61 | ci.tf role never created | account | No |
| I22 game day | PARTIAL | #25 / #60 | chaos-drill.md (DB pod), pod kill, scale-to-0 alert drill | the DB drill fired no alert (its own doc says so); alert only to mock; no external-503 drill; no accurate AI diagnosis of a real failure | Yes except real phone |
| I23 postmortem, 5 runbooks | VERIFIED | #25 / #38 | postmortem-01.md, RUNBOOKS.md | - | - |
| I24 WAF, budget alerts | HUMAN | #48 / #61 | budget resource in ci.tf, not applied; no WAF | account | No |
| I25 cost breakdown | VERIFIED | #48 / #61 | finops.md list-price estimates | - | - |

Not applicable, considered: deterministic AI evals (no AI feature in the product); SPF/DKIM/DMARC (the app sends no email); WebSocket/SSE pass-through (none exists).

## Deliverables
C1 HUMAN (private). C2 PARTIAL (9 Issues open: 16,23,24,25,26,35,45,48,49). C3 PARTIAL (no live URLs). C4 VERIFIED. C5 PARTIAL (interviews empty; CHANGELOG.md at root, brief lists it under docs/product/). C6 VERIFIED. C7 PARTIAL (no $/feature log). C8 VERIFIED (exists; quality in V17-V19). C9 PARTIAL (no TLS/DNS proof). C10 VERIFIED (9 pages). C11 VERIFIED (3, 3, 2 pages; dev-info has errors below).

## Disagreements with requirements-matrix.md (and dev-info.md)
1. R7 PARTIALLY -> VERIFIED (old local paths are not secrets). R8 PARTIALLY -> VERIFIED with the caveat above.
2. P2 VERIFIED -> PARTIAL (timing above). P5 NOT IMPLEMENTED -> PARTIAL (1 of 3 exists; the other validation files are unexecuted plans). P10 PARTIALLY -> VERIFIED.
3. V10 NOT IMPLEMENTED -> PARTIAL; "no voice" is false in matrix and dev-info.md: telegram_bot.py transcribes with Whisper and test_telegram_bot.py:86,97 cover it.
4. V20 VERIFIED -> PARTIAL (no before/after graphs). V21 VERIFIED -> PARTIAL.
5. I8 VERIFIED -> PARTIAL (startupProbe). I20 NOT IMPLEMENTED -> PARTIAL. I21 NOT IMPLEMENTED -> HUMAN.
6. V5 VERIFIED: agree, margin thinner than stated (2 weak entries).
7. dev-info.md "collects ... recent commits": responder.py does not; only the otel-incident-triage skill does.
8. dev-info.md "Its default base branch is stale": the code default is main; the docs (ORCHESTRATOR.md) are what is stale.
9. AUDIT.md R2 "Fixed": false (defect above).
10. Matrix commit reference and "10 Issues open" are out of date.

## Closable now (no money, accounts, people, credentials), by grade impact
1. Airbnb core: dynamic pricing plus review/deposit state machine (simulated escrow, labelled), with tests and ADR. P1.
2. Load tests: browser users at all 7 tiers, Web Vitals, DB connections, cost column, before/after graphs, a booking/login browser journey. V17-V20. Needs laptop time.
3. Orchestrator: E2E, contract drift and alembic in QA; red-test-first for bugs; deploy to kind dev; fix docs. V7, V9, V10, V23.
4. Fix the daily spend cap and the false statements in dev-info, matrix, AUDIT. Cheap; protects Q&A credibility.
5. Red-team probe job on every PR (IDOR, auth, injection, races, rate limit). V22.
6. Deploy pipeline on kind with automatic rollback. I15.
7. Queue and worker (Redis) for notifications and geocoding. I17, I10.
8. Observability and drills: user_id, node USE dashboard, faster 5xx alert, external-503 and DB drill that fire alerts, commit diff in responder. I11-I13, I22, V13.
9. Sealed Secrets (I20); startupProbes (I8); CloudNativePG (I16).
10. FinOps script, filled cost side of unit economics, dead-code and acceptance gates. V24, P11, V25, V21.

One human action unlocks much: a headless `claude` login allows real orchestrator runs (V4, V7, V8, V24). A free Telegram bot token then unlocks V10-V12 (DEV on .kz still needs the domain).
