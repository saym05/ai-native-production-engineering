# Project checkpoint

Resume point if a session is interrupted. Updated 2026-12-12. Deadline: 2026-12-17 23:59.

## On `main`
Backend (FastAPI, PostgreSQL, OpenAPI 3.1), React frontend with Playwright E2E, CI gates, k6 suite, containers, kind dev/prod, OpenTelemetry with a Grafana dashboard, runbooks, orchestrator, three custom skills, product reviews and validation templates.

Load test (#24, PR #56): 1K, 5K, 10K pass, 25K misses p95, 50K and above exhaust database connections. Fixes found by it: #52 (Argon2 memory), #55 (geo search in SQL).

## In progress
| Work | Issue | State |
|---|---|---|
| UI, RU/KK/EN, accessibility, growth loop | #47, #46 | Agent working in its own worktree |
| PgBouncer and 50K rerun, backups, logs, alerts, AI on-call, chaos, postmortem, IaC, FinOps | #48, #25 | Agent working in its own worktree |
| README, Windows scripts, validation guide | #50 | This branch |
| Async worker | #48 | After the two agents' PRs |
| Red-team QA, security audit, FinOps report, 10+ skills | #49 | After the two agents' PRs |
| Pain mining (0 of 100 complaints) | #45 | Needs a decision, see below |
| Telegram pipeline | #23 | Code done, needs a bot token |
| Price history via a real orchestrator run | #35 | Blocked on CLI login and spend approval |
| Presentation and infographics | #26, #2 | Last |

## Actions only the team can do
1. **Claude CLI login** (the orchestrator cannot run without it): run `claude auth login` in a terminal.
2. **Approve orchestrator spend** (proposed cap $3 per run). No paid run happens without a yes.
3. **Telegram bot token** from @BotFather and your chat id; put them in a local `.env`, never in chat or Git. See `docs/agents/PHONE.md`.
4. **Teammates' GitHub handles.** Solo projects are not permitted; each member needs their own commits.
5. **Budget for `.kz` domain and managed Kubernetes** (required by 3.1 and 3.4).
6. **15 real interviews, 20 real users, 3 LOIs** or pilot users. Guide: `docs/product/`.
7. **Before making the repo public:** an earlier commit (merged in PR #44) contains a local temp path with the Windows username. Publishing as is or approving a history rewrite is your decision.
8. **Make the repo public** and upload the `.txt` link to Moodle.
9. **Pain mining.** Automated collection from App Store review feeds was stopped (robots.txt and a permission refusal). Either collect reviews by hand in a browser and run `scripts/pain_mining/code_reviews.py`, or get permission from the source.

## Do not
- Push to `main`, force-push or rewrite history.
- Record any number, user or run that did not happen.
