# Turaq: instructor Q&A for three speakers

Three minutes of questions follow the seven-minute defense. Answer in two or three sentences. If the question belongs to another speaker, say "Speaker 2 built that part" and hand over. If you don't know, say so.

## Common questions (anyone)

1. **What is Turaq in one sentence?** A long-term rental service that shows the full monthly cost and the move-in cost of a flat before the renter calls anyone.
2. **Why not just use Krisha or OLX?** They are where the inventory is today. On OLX we found no filter for utilities, deposit or commission. We could not verify Krisha's listing pages, so we make no claim about them.
3. **Why not just ask ChatGPT?** A prompt has no listing inventory, cannot lock a viewing slot that two renters want, and cannot alert you when a price drops next week.
4. **Is it really deployed?** Yes, https://turaq.com.kz answers over HTTPS from a VPS with Docker Compose. The Kubernetes setup and its drills ran on a laptop.
5. **Are these real apartments?** Most listings you see are demonstration data with invented prices and stock photos, and the site says so. We don't claim real inventory.
6. **How many tests do you have?** 438 passing in CI on main at commit 12d4854: 274 backend, 62 frontend, 88 orchestrator and 14 browser tests. One browser test is skipped.
7. **Did all the load tests pass?** No. All seven tiers ran. 1K, 5K and 10K pass; 25K, 50K, 75K and 100K fail our two-second p95 limit.
8. **What did AI write and what did you do?** Claude Code and Codex wrote much of the code and documentation. People chose the scope, ran the interviews, reviewed and merged the work. Each of you should add one example of something you personally decided or checked.
9. **What was the hardest problem?** Behavior under load: password hashing exhausted memory at 5K users, and errors went from 79.54% to 0% after we fixed it.
10. **What is not finished?** A cloud load test, a managed database, retention data, verified price-drop delivery, voice commands and automated promotion to production.
11. **What would you do with one more month?** Get real landlord inventory, measure day-7 and day-30 retention, and rerun the load test on separate cloud machines.
12. **How does it make money?** The hypothesis is that landlords and agents pay per month. We model 3,000 ₸ per paying lister. Nobody has paid yet.

## Speaker 1: product and validation

- **How did you validate the problem?** Mom Test interviews about people's last search. The team recorded 15: 10 renters and 5 landlords, 11 of them within our original criteria. Six of ten renters described costs they learned late.
- **Why 11 and not 15?** Four landlords were outside Almaty and Astana. We expanded to seven cities later, so we report both numbers instead of hiding the change.
- **Are the 20 users verified?** The team confirmed 20 external participants on 17 December and keeps the export in the repository. No independent party has audited it.
- **Are they active?** Three of the twenty had booked a viewing or set an alert. Nobody had reached day seven, so we have no retention number.
- **How did you test demand?** A written argument against a chat-only product, a study of 158 archived complaints (only 3 inside our two-year window), and three people who agreed to give weekly feedback. It is partial evidence. We have no paid conversion.
- **Did you do three feedback-to-ship cycles under 24 hours?** Not provably. Map search shipped after two people asked for it, but we don't have verified timings for three cycles.
- **Who are the competitors?** Krisha.kz and OLX.kz for long-term listings; Airbnb for short furnished stays.
- **What are the unit economics?** A model: about 126 ₸ per active user a month at 1K users, 15 ₸ at 10K, 8 ₸ at 100K, on published Yandex Cloud Kazakhstan prices. Price, conversion and acquisition cost are assumptions.
- **What if landlords won't enter utilities?** Then the listing is flagged "utilities unknown". We never treat a missing number as zero.

## Speaker 2: architecture and AI-native development

- **Walk me through a request.** The browser calls FastAPI, FastAPI validates the query, reads PostgreSQL through PgBouncer and computes monthly and move-in cost in one pure module, `backend/app/costs.py`.
- **Why OpenAPI?** It is the single contract. The frontend client is generated from it, and CI fails if the API and the contract differ.
- **How do you prevent double booking?** A unique index in PostgreSQL allows one confirmed booking per viewing slot. The database enforces it, so two simultaneous requests cannot both win.
- **How does authentication work?** Passwords are hashed with Argon2id and the API issues JWTs. Google sign-in exists in the code but has not been verified live.
- **How do landlord contacts work?** The contact is shown on request. It is merged into main; check the public listing before claiming it is live.
- **What is context engineering here?** `AGENTS.md`, the specs and the decision records: the agent reads the boundaries, commands and invariants before it edits anything.
- **What is loop engineering?** Act, run the checks, read the failure, try again, with a limit. For bugs the loop starts from a failing test.
- **What is graph engineering?** The orchestrator is a state graph. Code decides the next node; a model only does the work inside a node. There are retry limits, budgets and a human gate.
- **Which skills did you write?** `turaq-cost-invariants`, `openapi-drift-auditor` and `otel-incident-triage`.
- **Did the orchestrator work end to end?** Partly. A Telegram text request ran Codex, passed QA after a retry and reached GitHub; an operator finished opening the pull request. Production promotion has only been tested with fakes.
- **Is the agent safe to run?** Model calls and tests run in a locked-down container and escape attempts were blocked. It still shares the host kernel, so we rate the remaining risk Medium.
- **What do the tests not catch?** Live third-party behavior. External APIs are faked in tests.

## Speaker 3: demo, infrastructure and results

- **Why Docker and Kubernetes both?** Docker Compose runs the public site on one VPS because it is cheap and simple. Kubernetes on kind let us rehearse autoscaling, pod failure and rollback.
- **What does OpenTelemetry give you?** Traces, metrics and logs in one Grafana stack. A log line carries a trace id, so we can go from an error to the request that caused it.
- **What happens if a pod dies?** In our drill all 70 requests were answered while an API pod was killed.
- **What happens if the database dies?** That is a single point of failure today. We have a backup and restore drill (20.2 seconds, 8 tables checked), but no replica.
- **How did you simulate 100K users on a laptop?** With Little's Law: 100K users at our think time become 833 concurrent virtual users in k6. It is a model of load, not 100K real people.
- **Where is the bottleneck now?** CPU on the API pods from 25K, with the autoscaler already at its maximum. p95 at 25K is 2.5 seconds.
- **What did you optimize?** Password-hash memory, search and allocator memory, database connections with PgBouncer, and an admission limit. For example, 10K errors went from 13.71% to 0%.
- **Is it secure?** HTTPS with an SSL Labs grade A on 17 December, Argon2id, secret scanning and SAST in CI. Open items: the public site sends no HSTS header (Issue #201) and two dependency advisories need upgrades (Issue #202).
- **How is data persisted?** PostgreSQL with forward-only Alembic migrations and a daily backup job in the cluster setup. Off-node backups are not built.
- **Could this go to production at scale tomorrow?** No. It needs a cloud load test, a managed database with a replica and a secrets manager first.

## Pronunciation guide

| Term | Say it like |
|---|---|
| Turaq | too-RAHK |
| tenge | TEN-geh |
| Almaty | al-mah-TIH |
| Krisha | KREE-sha |
| FastAPI | fast ay-pee-EYE |
| PostgreSQL | POST-gres |
| PgBouncer | pee-jee BOWN-ser |
| Kubernetes | koo-ber-NET-eez |
| OpenTelemetry | open teh-LEM-eh-tree |
| OpenAPI | open ay-pee-EYE |
| Argon2id | AR-gon two eye-dee |
| orchestrator | OR-kes-tray-ter |
| p95 | pee ninety-five (95% of requests were faster than this) |
| latency | LAY-ten-see |
| throughput | THROO-put |

## If the live demo fails

Give it ten seconds, no more. Then go back to slide 7 and keep talking.

- **No internet or the site is slow:** "The venue network isn't cooperating, so I'll use a screenshot we took from the same page today." Point at the right-hand card: 260 rent, plus 19 utilities, 279 a month, 799 to move in.
- **The search shows strange listings first:** someone has added a test listing to the public site. Open the flat directly at https://turaq.com.kz/listings/14 and continue.
- **The page is in Russian:** click "English" at the top right. If there is no time, the numbers are the same; keep going.
- **Listing 14 is gone or changed:** do not improvise numbers. Switch to slide 7 and narrate the screenshot.
- **The laptop freezes:** another speaker opens the PDF on their phone or laptop while you explain the formula: monthly total is rent plus utilities; move-in cost adds deposit and commission.
