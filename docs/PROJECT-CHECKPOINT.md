# Project checkpoint

Updated 2026-12-15. Deadline: 2026-12-17 23:59.

## On `main`
Rentals app (geo search, full monthly cost, viewing booking without double booking, viewing lifecycle, two-sided reviews, sandbox deposit escrow, price comparison with demand-based advice, Google sign-in, alert worker), RU/KK/EN web app, CI gates, containers, local kind dev/prod with PgBouncer and backups, observability and on-call helper, sandboxed orchestrator with DEV deploy, rollback and gated PROD promotion, Telegram bot, an AI rental advisor (off without an API key), a redesigned web app with motion, k6 suite, security audit, unit economics, user-testing kit, defense deck.

Client round of 2026-12-15 (#118 to #126): 70 demo listings in seven cities, city and interior photographs, password recovery by e-mail, the advisor over search results, one icon set and a winter hat, plainer homepage wording. The owner approved the look on 2026-12-15. Not done: a Gstack design review of this round (#125), native-speaker review, a real mail provider, a live OpenAI call.

## Load
Reliable: protocol-only run before #83/#84, all tiers under 1% errors, p95 within 2 s to 10K (25K once in three runs), 5 to 11 s at 50K to 100K. Newer code: 25K checked once, p95 2.3 s. The all-tier browser run is contaminated by the generator. See `docs/load-testing/REPORT.md`.

## Not run for real
A model run of the orchestrator, the Telegram bot, Google sign-in, PROD promotion, any cloud.

## What the team must do
[docs/submission/CHECKLIST.md](submission/CHECKLIST.md)

## Gaps an agent could still close
CI deploy pipeline, secrets manager, user id in request logs, red-team job on pull requests, cost-per-feature log (needs a real run), a clean load run with the generator on another machine.
