# Project identification

> Superseded on 2026-12-12. Written on 2026-12-11, before the product existed; kept as history. Current status: `requirements-matrix.md` and `missing-materials.md`.

Date: 2026-12-11. Question: which repository holds the AI-Native Production Engineering final project?
Result: **no confirmed project repository found.** `saym05/rentscout` was inspected and is most likely an earlier course assignment. It is not the final project.

## Sources searched

| Source | Method | Result |
|---|---|---|
| GitHub repos owned by the account | `gh repo list` | 2 repos: `ai-native-production-engineering` (this one) and `rentscout` |
| GitHub orgs and collaborator repos | `gh api user/orgs`, `user/repos?affiliation=collaborator,organization_member` | none |
| PRs and Issues involving the account | `gh search prs/issues --involves` | only these two repos |
| Local drive `D:\` (FinMate excluded) | file-name search for course terms, AGENTS.md, k6, Terraform, Helm, cusdev, orchestrator; text search for course name and `final-project-requirements` | no course material outside this folder. `D:\track` is an unrelated time-tracker backend (3 commits, 2026-10-19). `D:\Uni\final project` belongs to the MAR 313 marketing course |
| `D:\` root phone screenshots | names only, not opened | several are dated 2026-11-02, the day the rentscout Issues were opened. Possibly related; the owner should say |

## rentscout (cloned read-only, commit `73b7244`, 2026-10-20)

What it is: a React + TypeScript + Vite frontend with a FastAPI + SQLAlchemy + Alembic backend on SQLite. It compares rental listings by real monthly cost. All listings are labelled demo data.

Evidence that it is a separate assignment and not the final project:

| Finding | Source in rentscout |
|---|---|
| Brainstorming says "The assignment (Part II) was shared ... follow the two aishippingblog guides, GitHub Issues, SQLite+ORM, iterations mock→contract→memory→SQLite→integrate" | `docs/brainstorming.md` |
| One commit by one author; the final project is a team of 4 roles | `git log` |
| "No GitHub repo was created, per the user's instruction"; live sources: none; manual testing: not done | `docs/known-limitations.md` |
| No deployment, domain, container, Kubernetes, observability or load-test files | repository tree |
| No interviews, users, validation or unit economics; demo cities are in EUR/GBP/CAD/USD markets, with no KZ/CIS angle | `docs/product-spec.md`, demo data |
| OpenAPI 3.0.3 (the final project requires 3.1); no CI workflows | `openapi.yml`, no `.github/` |
| "Agents" are role instruction files (`pm.md`, `software-engineer.md`, `qa.md`, `qa-engineer.md`), not a graph orchestrator with budgets and run logs | repo root |
| 10 Issues (all open, titled `[E2E] ...`, opened 2026-11-02), 0 PRs. Some titles name features the app does not have (user auth, homepage search bar) | GitHub Issues |

What it would contribute if the owner decides to build the final project on it: see the "rentscout" column in `requirements-matrix.md`. Its test results (126 pytest, 26 Vitest, 44 domain tests, Playwright 8 of 10) are self-reported in `docs/testing.md` dated 2026-10-20 and were not re-run here.

## Decision needed from the owner

Either point to the real team repository, or confirm that the team will build the final project on rentscout. Until then, the presentation keeps every result slot as Missing evidence, and no rentscout data appears on the slides.
