# Action plan to 17 December 2026

> Superseded on 2026-12-12. Written on 2026-12-11, before the product existed; kept as history. Current status: `requirements-matrix.md` and `missing-materials.md`.

Written 2026-12-11, six days before the deadline (17 Dec 23:59; later commits do not count). Current evidence coverage is 1.4% weighted (`requirements-matrix.md` section E). That figure measures inspectable evidence, not a grade.

Every task below produces real evidence or nothing. No interview, user count, deployment, or load result may be written unless it happened.

## Step 0, today: unblock

| Task | Why | Who |
|---|---|---|
| Name the team repository, or confirm rentscout as the base | Every other task depends on it | owner |
| Confirm team members and roles | Q&A is individual; slides 1 and the speaking plan need names | owner |
| Make the course repo public, after the gitleaks scan | Required for submission (D4) | owner |
| Approve or refuse paid cloud spend, with a monthly cap | Domain, cluster and managed DB cost money | owner |

## Priority list

Impact is the share of the rubric a task can unlock. Complexity is for a small team working full time. "Feasible by 17 Dec" is an honest estimate.

| # | Task | Rows | Impact | Complexity | Feasible by 17 Dec | Depends on |
|---|---|---|---|---|---|---|
| 1 | Specs in `docs/specs/` (PRD, ARCHITECTURE, DATA_MODEL), OpenAPI 3.1, CI job that fails on contract drift | V1 | Dev, high | Low | Yes, 1 day. rentscout already has a 3.0.3 contract and checker | Step 0 |
| 2 | AGENTS.md, 3-5 ADRs, `SKILLS_INVENTORY.md` listing skills actually used, 2 custom skills | V2, V4, V5 | Dev, high | Low | Yes, 1 day | 1 |
| 3 | All work through labelled Issues and evidence-rich PRs from now on (spec diff, tests, security summary) | D6, V7 | Dev, medium | Low | Yes, ongoing | 1 |
| 4 | CI: lint, types, tests, E2E, gitleaks, image scan on every PR | V7, I7 part | Dev + Infra | Medium | Yes, 1 day | 1 |
| 5 | Deploy to a `.kz` domain over TLS with dev and prod, on the cheapest approved platform | I1, I2, I3 part | Infra, high | Medium | Yes, 1-2 days, if domain registration clears in time | cloud approval, domain purchase |
| 6 | Bounded agent orchestrator (graph, retries, budget, run log saved to repo), one real run on an Issue | V3, V6 | Dev, high | Medium-high | Partly: one working graph with logs is realistic; a polished one is not | 1, 2 |
| 7 | One phone-triggered run end to end (message, Issue, PR, DEV URL, screenshots) | V8 | Dev, high | Medium | Yes, if item 6 works | 5, 6 |
| 8 | OpenTelemetry traces and one dashboard; one SLO alert to a phone | I5, V9 part | Infra, medium | Medium | Partly | 5 |
| 9 | k6 load test, first 2-3 tiers with Little's Law shown; `REPORT.md` with one bottleneck before/after | V11, V12 | Dev + Infra | Medium | Partly: 1K-10K tiers. 100K needs paid capacity | 5 |
| 10 | Mom Test interviews with real target users, log and synthesis | P3 | Product, high | Medium (calendar-bound) | Partly: 5-8 honest interviews; 15 is unlikely in 6 days | Step 0 |
| 11 | Competitor teardown (3) and one validation method (pain mining from public reviews or a fake-door page) | P4, P5 | Product, medium | Low | Yes | none |
| 12 | Unit economics sheet from real price lists | P8 | Product, medium | Low | Yes | 5 |
| 13 | Real external users (20) and 3 feedback cycles | P7, P9 | Product, high | High | Unlikely in full. Report the real count | 5, 10 |
| 14 | Kubernetes with HPA and PDB, IaC with remote state, chaos drills, postmortem | I4, I6, I10 | Infra, high | High | Unlikely in full; pick one drill if a cluster exists | 5, cloud approval |
| 15 | Fill the deck: replace placeholders with the evidence above, rebuild PDF, PPTX and HTML | D8 | presentation | Low | Yes, last day | all above |

## What cannot be done honestly in six days

Fifteen interviews, twenty retained external users, three feedback cycles under 24 hours, and a 100K-user load test each need more calendar time or paid capacity than remains. The deck should show the real numbers reached and the gap, which the slides already support through the Required against Achieved layout.

## Suggested order

Day 1: step 0, items 1, 2, 11. Day 2: items 3, 4, 5. Day 3: items 6, 10 starts. Day 4: items 7, 8, 12. Day 5: item 9, interviews continue. Day 6 (16 Dec): item 15, two timed rehearsals. 17 Dec: buffer only, submit the link before 23:59.
