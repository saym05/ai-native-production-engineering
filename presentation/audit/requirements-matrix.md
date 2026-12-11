# Requirements matrix

Source: `presentation/source/final-project-requirements.md` (copy of the official file).
Updated 2026-12-11 after the project search in `project-identification.md`.

Status values
- VERIFIED: the artifact was inspected and meets the requirement.
- PARTIALLY VERIFIED: the artifact exists and meets part of the requirement.
- NOT IMPLEMENTED: the artifact was inspected and the requirement is absent or contradicted.
- NOT VERIFIED: a claim exists but could not be checked here.
- MISSING EVIDENCE: nothing was found in any source searched.

Two status columns. "Course repo" is `saym05/ai-native-production-engineering`, the only repository confirmed for this course. "rentscout" shows what `saym05/rentscout` (commit `73b7244`) would contribute if the owner confirms it as the project base. It is not confirmed.

## A. Defense and submission rules (not weighted)

| ID | Requirement | Course repo | Evidence |
|---|---|---|---|
| D1 | 7 min presentation + 3 min individual Q&A | NOT VERIFIED | 6:38 planned in `source/deck_content.py`; no human rehearsal yet |
| D2 | Order: Product, Architecture + AI process, one demo, Infra + load | VERIFIED | slide list in `source/deck_content.py`, `index.html` |
| D3 | One feature demo, not login or CRUD | MISSING EVIDENCE | feature not chosen (`demo-script.md`) |
| D4 | Public GitHub repo, link in `.txt` on Moodle | NOT IMPLEMENTED | repo is PRIVATE (`gh repo view`, 2026-12-11) |
| D5 | Deadline 17 Dec 23:59 | NOT VERIFIED | open until the deadline |
| D6 | Every change through a labelled Issue; PRs say `Closes #n` | PARTIALLY VERIFIED | Issues #1, #2; PR #4 `Closes #1`, PR #5 `Refs #2`; no application history yet |
| D7 | No `.env` or secrets in tree or history | PARTIALLY VERIFIED | gitleaks CI passed on PRs #4 and #5; covers the course repo only |
| D8 | Final PDF + 3 infographics, each max 3 pages | PARTIALLY VERIFIED | files exist, 2 pages each; content waits on evidence |

## B. Part 1 Product (30%)

| ID | Requirement | Course repo | rentscout | Note |
|---|---|---|---|---|
| P1 | Track A or B, reference product, not a blind clone | MISSING EVIDENCE | MISSING EVIDENCE | rentscout has a feature spec, no track or reference product |
| P2 | Four gstack reviews in `docs/product/` | MISSING EVIDENCE | MISSING EVIDENCE | |
| P3 | 15+ Mom Test interviews | MISSING EVIDENCE | MISSING EVIDENCE | |
| P4 | 3+ AI-era validation methods | MISSING EVIDENCE | MISSING EVIDENCE | |
| P5 | 3 competitors, kill/pivot criteria | MISSING EVIDENCE | MISSING EVIDENCE | |
| P6 | V1 walking skeleton, features trace to validated pains | MISSING EVIDENCE | NOT VERIFIED | working app built 2026-10-19..20, but no validated pains to trace to |
| P7 | 20+ external users, UTM to Day-7 funnel | MISSING EVIDENCE | MISSING EVIDENCE | |
| P8 | Unit economics at 1K/10K/100K, growth loop | MISSING EVIDENCE | MISSING EVIDENCE | |
| P9 | 3+ feedback-to-ship cycles under 24 h, `CHANGELOG.md` | MISSING EVIDENCE | MISSING EVIDENCE | |

## C. Part 2 Development (40%)

| ID | Requirement | Course repo | rentscout | Note |
|---|---|---|---|---|
| V1 | PRD, ARCHITECTURE, DATA_MODEL; OpenAPI 3.1 source of truth; CI fails on drift | MISSING EVIDENCE | PARTIALLY VERIFIED | `docs/product-spec.md`, `docs/architecture.md`, `openapi.yml` is 3.0.3, `scripts/check_openapi.py` exists, no CI |
| V2 | AGENTS.md / CLAUDE.md, ADRs | MISSING EVIDENCE | PARTIALLY VERIFIED | `AGENTS.md`, `CLAUDE.md`, `docs/decisions.md` (decision log, not ADR files) |
| V3 | Bounded agent loop with hard budget | MISSING EVIDENCE | MISSING EVIDENCE | |
| V4 | 10+ open-source skills, `SKILLS_INVENTORY.md` | MISSING EVIDENCE | MISSING EVIDENCE | |
| V5 | 2-3 custom skills | MISSING EVIDENCE | NOT IMPLEMENTED | role files exist, but they are not skills |
| V6 | State-persisted orchestrator graph, run logs, cost | MISSING EVIDENCE | NOT IMPLEMENTED | manual role hand-off described in `AGENTS.md` |
| V7 | Evidence-rich PRs | MISSING EVIDENCE | NOT IMPLEMENTED | 0 PRs; 1 commit |
| V8 | Phone to Issue to DEV URL, with proof | MISSING EVIDENCE | MISSING EVIDENCE | |
| V9 | SLO phone alert + read-only AI on-call | MISSING EVIDENCE | MISSING EVIDENCE | |
| V10 | 3+ real external APIs with resilience, mocks in CI | MISSING EVIDENCE | NOT IMPLEMENTED | demo sources and fixed demo rates only (`docs/known-limitations.md`) |
| V11 | Load simulation suite, 7 tiers, Little's Law | MISSING EVIDENCE | MISSING EVIDENCE | |
| V12 | `docs/load-testing/REPORT.md` with bottleneck log | MISSING EVIDENCE | MISSING EVIDENCE | |
| V13 | Advanced items (optional) | MISSING EVIDENCE | MISSING EVIDENCE | |

rentscout also reports tests that are not a separate row: 126 pytest, 26 Vitest, 44 domain tests, Playwright 8 of 10 then "fixed, not re-run" (`docs/testing.md`). Status NOT VERIFIED until re-run.

## D. Part 3 Infrastructure (30%)

| ID | Requirement | Course repo | rentscout | Note |
|---|---|---|---|---|
| I1 | `.kz` domain and subdomains | MISSING EVIDENCE | MISSING EVIDENCE | |
| I2 | TLS, HSTS, SSL Labs A/A+ | MISSING EVIDENCE | MISSING EVIDENCE | |
| I3 | Ingress: routing, rate limits, headers, compression | MISSING EVIDENCE | MISSING EVIDENCE | |
| I4 | Registry + Kubernetes, scanned images, probes, HPA, PDB | MISSING EVIDENCE | MISSING EVIDENCE | |
| I5 | OpenTelemetry end to end, dashboards, SLO alerts | MISSING EVIDENCE | MISSING EVIDENCE | |
| I6 | IaC with remote state, plan on PRs | MISSING EVIDENCE | MISSING EVIDENCE | |
| I7 | CI/CD with rollout and auto-rollback | MISSING EVIDENCE | MISSING EVIDENCE | |
| I8 | Managed Postgres + pooling, queue, backups, restore drill | MISSING EVIDENCE | NOT IMPLEMENTED | SQLite only |
| I9 | No secrets in Git, secrets manager, GitHub OIDC | PARTIALLY VERIFIED | MISSING EVIDENCE | course repo: `.gitignore`, gitleaks pre-commit + CI; no secrets manager or OIDC |
| I10 | 2 chaos drills, postmortem, 5 runbooks | MISSING EVIDENCE | MISSING EVIDENCE | |
| I11 | WAF/DDoS, billing alerts, `finops.md` | MISSING EVIDENCE | MISSING EVIDENCE | |

## E. Evidence coverage (not a grade)

Formula per part: (VERIFIED rows + 0.5 × PARTIALLY VERIFIED rows) ÷ rows in that part. Weighted total uses the official part weights. This measures how much of the rubric has inspectable evidence. It is not the instructor's grade.

| Part (weight) | Rows | Course repo | rentscout, if confirmed |
|---|---|---|---|
| Product (30%) | 9 | 0 of 9 = 0% | 0 of 9 = 0% |
| Development (40%) | 13 | 0 of 13 = 0% | 2 partial = 1.0 of 13 = 7.7% |
| Infrastructure (30%) | 11 | 1 partial = 0.5 of 11 = 4.5% | 0 of 11 = 0% |
| Weighted | | 1.4% | 3.1% |

## F. Notes

1. The brief's per-slide durations sum to 420 s with no buffer; the deck plans 398 s.
2. Perplexity MCP is not installed; Firecrawl is the substitute (`skills-usage.md`).
3. The rubric asks for "ECR+EKS or equivalent", so slide 8 must name the platform actually used.
