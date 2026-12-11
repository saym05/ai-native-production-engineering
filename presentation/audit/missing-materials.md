# Missing Materials (consolidated)

Nothing below may be estimated or written from memory. Each item unlocks the slide shown.

| # | Needed from the team | Unlocks | Owner (suggested by course roles) |
|---|---|---|---|
| 1 | Application source code (or path to the repo that holds it) | everything | all |
| 2 | Team member names and actual role of each | S1, speaking plan, Q&A | all |
| 3 | Product name, track (A or B), reference product | S1, S2 | Product |
| 4 | gstack outputs: office-hours, ceo-review, design-review, eng-review, plus what was cut | S3 | Product |
| 5 | Mom Test script, log (>=15), synthesis | S3, S7 | Product |
| 6 | AI-era validation proof (>=3 methods) | S3 | Product |
| 7 | Acquisition funnel data, user count, Day-7 retention | S3 | Product |
| 8 | Unit economics at 1K/10K/100K | S3, product-info | Product |
| 9 | CHANGELOG.md and 3 iteration PRs | S3 | Product |
| 10 | docs/specs: PRD, ARCHITECTURE, DATA_MODEL, openapi.yaml, ADRs | S4, S5 | Full-stack |
| 11 | SKILLS_INVENTORY.md, custom skills, usage evidence | S6 | AI |
| 12 | Orchestrator code, graph, run logs, token/cost | S5 | AI |
| 13 | Phone-triggered Issue, run log, merged PR, DEV URL, phone screenshots | S6, dev-info | AI |
| 14 | External API list and resilience code/tests | S4, S6 | Full-stack |
| 15 | Test reports (unit, integration, contract, E2E) | S6 | Full-stack |
| 16 | Domain, DNS, SSL Labs screenshot, ingress config | S8 | Platform |
| 17 | Kubernetes manifests, HPA, PDB, Trivy CI, IaC | S8 | Platform |
| 18 | OTel dashboards, alert rules, AI on-call output | S8 | Platform |
| 19 | Load-test suite and REPORT.md for 7 tiers, bottleneck log | S9 | Platform |
| 20 | Backup-restore drill, chaos postmortem, runbooks, FinOps | infra-info | Platform |
| 21 | Real product screenshots and a short demo recording | S1, S7 | all |

## Repository-level blockers (updated 2026-12-11)

- No confirmed project repository. `saym05/rentscout` was inspected and looks like the earlier "Part II" assignment (`project-identification.md`). Item 1 above is still the first blocker: the owner must name the team repository or confirm rentscout as the base.
- The course repository is **private**. The course requires a public repo. Make it public only after a clean full-history secret scan (gitleaks CI already passes on `main`'s PRs).
- `main` now exists (empty bootstrap commit, then PRs #4 and #5 merged).

The prioritized plan for closing these gaps before 17 December is in `action-plan.md`.
