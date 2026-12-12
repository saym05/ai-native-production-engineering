# Project checkpoint

Resume point if a session is interrupted. Updated 2026-12-12. Deadline: 2026-12-17 23:59.

## On `main`
Backend (FastAPI, PostgreSQL, OpenAPI 3.1), React frontend in Russian, Kazakh and English, growth loop and anonymous funnel (#57, #58), CI gates, k6 suite, containers, kind dev/prod with PgBouncer, daily backups and restore drill (#59), OpenTelemetry metrics, traces and logs, alert rules, read-only on-call helper with a mock phone, chaos drill and postmortem (#60), Terraform (validated, never applied), secret rotation, cost estimate (#61), orchestrator, three custom skills, product reviews and validation templates.

Load test (#24, #48), final code: all seven tiers under 1% errors; p95 within 2 s up to 25K (one of three runs), 5 to 11 s at 50K to 100K (#68). Security audit merged (#67, `docs/security/AUDIT.md`); one High risk stays open: the orchestrator is not a sandbox.

## Next
| Work | Issue | State |
|---|---|---|
| Presentation and infographics | #26, #2 | Next |
| 10+ skills record, FinOps $/feature | #49 | With the presentation |
| Grading audit and final report | | After the presentation |
| Async worker | #48 | Not started |
| Pain mining (0 of 100 complaints) | #45 | Needs a decision, see below |
| Telegram pipeline | #23 | Code done, needs a bot token |
| Price history via a real orchestrator run | #35 | Blocked on CLI login and spend approval |

## Actions only the team can do
1. **Claude CLI login** (the orchestrator cannot run without it): run `claude auth login` in a terminal.
2. **Approve orchestrator spend** (proposed cap $3 per run). No paid run happens without a yes.
3. **Telegram bot token** from @BotFather and your chat id; put them in a local `.env`, never in chat or Git. See `docs/agents/PHONE.md`.
4. **Teammates' GitHub handles.** Solo projects are not permitted; each member needs their own commits.
5. **Budget for `.kz` domain and managed Kubernetes** (required by 3.1 and 3.4).
6. **15 real interviews, 20 real users, 3 LOIs** or pilot users. Guide: `docs/product/`.
7. **Before making the repo public:** earlier commits (PR #44 and `d5e9ab8` in PR #59) contain local paths with the Windows username. The current files are redacted. Publishing as is or approving a history rewrite is your decision.
8. **Make the repo public** and upload the `.txt` link to Moodle.
9. **Pain mining.** Automated collection from App Store review feeds was stopped (robots.txt and a permission refusal). Either collect reviews by hand in a browser and run `scripts/pain_mining/code_reviews.py`, or get permission from the source.

## Do not
- Push to `main`, force-push or rewrite history.
- Record any number, user or run that did not happen.
