# Project checkpoint

Updated 2026-12-13. Deadline: 2026-12-17 23:59. Development is stopped; what remains needs people, accounts or money.

## On `main`
Rentals app (geo search, full monthly cost, viewing booking without double booking, viewing lifecycle, two-sided reviews, sandbox deposit escrow, price comparison, alert worker), RU/KK/EN web app, CI gates, containers, local kind dev/prod with PgBouncer and backups, observability and on-call helper, orchestrator and Telegram bot tested with fakes, k6 suite, security audit, defense deck.

## Load
Reliable: protocol-only run before #83/#84, all tiers under 1% errors, p95 within 2 s to 10K (25K once in three runs), 5 to 11 s at 50K to 100K. Final code: 25K checked once, p95 2.3 s. The all-tier browser run is contaminated by the generator. See `docs/load-testing/REPORT.md`.

## What the team must do
[docs/submission/CHECKLIST.md](submission/CHECKLIST.md)

## Gaps an agent could still close
Deploy pipeline with automatic rollback, secrets manager, red-team job on pull requests, cost-per-feature log, a clean load run with the generator on another machine. Deliberately not started.
