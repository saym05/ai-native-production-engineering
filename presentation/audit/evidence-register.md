# Evidence Register

Every claim that appears in the deck, notes, or infographics needs one row here before it can leave "Missing evidence".
Status values: Measured, Calculated, Planned, Missing. Last updated 2026-12-11.

## Claims currently in the deck

| # | Claim on slide | Slide | Status | Source |
|---|---|---|---|---|
| E1 | Course requires 7-minute presentation + 3-minute individual Q&A | process | Measured (official text) | `source/final-project-requirements.md`, "Live Final Defense Protocol" |
| E2 | Mandatory section order: Product, Architecture + AI process, 1 feature demo, Infra + load | all | Measured (official text) | same file, "Part A" |
| E3 | Product validation targets: >=15 interviews, 4 gstack reviews, >=3 AI-era methods, >=20 users, >=3 cycles <24h, unit economics 1K/10K/100K | S3 | Measured (official text) | sections 1.2-1.5 |
| E4 | Reference agent graph nodes and edges | S5 | Measured (official text) | section 2.3 mermaid block |
| E5 | 10+ GitHub skills, 2-3 custom skills, >=3 external APIs | S6 | Measured (official text) | sections 2.2, 2.5 |
| E6 | Phone-to-DEV steps | S6 | Measured (official text) | section 2.4 |
| E7 | Infrastructure target components | S8 | Measured (official text) | part 3 |
| E8 | 7 load tiers and required metrics | S9 | Measured (official text) | section 2.6 |
| E9 | Little's Law L = λW | S9 | Measured (standard formula) | Little (1961), Operations Research 9(3); cited in `references.md` |

None of the rows above is a project result. Every project result slot is marked Missing.

## Project results (to fill)

| # | Claim | Slide | Status | Source (path, Issue, PR, log, screenshot) |
|---|---|---|---|---|
| R1 | Product name, value proposition | S1 | Missing | README / PRD |
| R2 | Team names and roles | S1 | Missing | team list + `git shortlog` |
| R3 | Track and reference product | S2 | Missing | `docs/product/` |
| R4 | Interview count and top pains | S3 | Missing | `docs/product/cusdev-log.md`, `cusdev-synthesis.md` |
| R5 | AI-era validation results | S3 | Missing | `docs/product/` |
| R6 | External users, activation | S3 | Missing | analytics export |
| R7 | Iteration cycles | S3 | Missing | `CHANGELOG.md`, PRs |
| R8 | Architecture components | S4 | Missing | `docs/specs/ARCHITECTURE.md`, source |
| R9 | Implemented agent graph, run logs, cost | S5 | Missing | `docs/agents/` |
| R10 | Skills counts and usage | S6 | Missing | `docs/agents/SKILLS_INVENTORY.md` |
| R11 | Phone-triggered run | S6 | Missing | `phone-triggered` Issue, PR, screenshots |
| R12 | Demo feature | S7 | Missing | cusdev synthesis + app |
| R13 | Live URLs, TLS grade, cluster | S8 | Missing | `docs/infra/` |
| R14 | Load test results per tier | S9 | Missing | `docs/load-testing/REPORT.md` |
| R15 | Bottleneck before/after | S9 | Missing | tuning log + dashboards |

## Candidate repository (not project evidence)

Facts read from `saym05/rentscout` at commit `73b7244` on 2026-12-11. None of these may appear on a slide unless the owner confirms rentscout as the project base.

| # | Fact | Status | Source |
|---|---|---|---|
| C1 | 1 commit, 1 author, 2026-10-20 | Measured | `git log` |
| C2 | 10 Issues, all open, opened 2026-11-02; 0 PRs | Measured | GitHub API |
| C3 | Stack: React + TS + Vite, FastAPI + SQLAlchemy + Alembic, SQLite | Measured | `README.md`, tree |
| C4 | OpenAPI 3.0.3, 12 operations; no CI | Measured | `openapi.yml`, no `.github/` |
| C5 | Tests: 126 pytest, 26 Vitest, 44 domain, Playwright 8/10 then not re-run | Self-reported, not re-run | `docs/testing.md` |
| C6 | All listings and exchange rates are demo data | Measured (repo's own statement) | `docs/known-limitations.md` |
| C7 | Built for an assignment called "Part II" | Measured (repo's own statement) | `docs/brainstorming.md` |

