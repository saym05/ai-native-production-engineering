# Likely questions and honest answers

Q&A is 3 minutes and checks each person's own contribution. These answers describe the repository on 2026-12-15. Before the defense each person reads the files behind their block and can explain them without this page. Do not claim work you did not do.

## Product (Product & Growth)

1. **What is the product in one sentence?** Long-term rentals in Kazakhstan, seven cities, where the full monthly cost in tenge is visible before you contact anyone.
2. **Which track?** Track B, row 12, Airbnb, narrowed to long-term rentals.
3. **Where did the idea come from?** The monthly-cost idea came from an earlier rental-comparison assignment. No code from it was reused (ADR-0001).
4. **How many customer interviews did you do?** Fifteen: ten student renters and five landlords. Eleven fit our original screener for Almaty and Astana; four landlords are in other cities. There are notes in `docs/product/cusdev-log.md` and no recordings in the repository.
5. **So how do you know the problem exists?** Six of ten student renters reported costs disclosed late. This is evidence from the sample only.
6. **Any users, revenue or letters of intent?** At 18:43 on 17 December we had 19 verified external users. Three had a booking or an alert. The three weekly commitments are separate from revenue or signed letters.
7. **Which demand proofs do you have?** We have the product argument, 158 archived complaints and three written weekly commitments. Only three complaints fit our two-year window. A second weekly round is pending.
8. **Why not collect complaints automatically?** The attempt was stopped by robots rules and a permission refusal, and we did not work around them.
9. **What are your kill criteria?** Five hypotheses with thresholds in `docs/product/kill-criteria.md`, set before any interview. For example, if 2 of 10 renters or fewer were surprised by the total cost, the wedge is dead.
10. **What did the gstack reviews change?** The headline moved from price alerts to total monthly cost, and payments, chat, dynamic pricing and Astana were cut. Client feedback on 15 December brought Astana back with five more cities. Sandbox escrow and a pricing rule came back later because Track B requires them. An AI agent ran the reviews without a founder answering live.
11. **Why can't ChatGPT do this?** It can add numbers. It does not hold today's listings, cannot lock a slot two renters want, and cannot send an alert next week. That shows Turaq is not a prompt wrapper, not that people want it.
12. **Who are the competitors?** krisha.kz, OLX.kz and Airbnb monthly stays. krisha.kz pages refused our automated request, so several of its cells say Unknown.
13. **How would you make money?** Undecided. The unit-economics file has a model with open inputs: no price, no acquisition cost.
14. **What does an active user cost at 10K?** About 15 ₸ a month in our model, against an assumed 150 ₸ of revenue. It is a calculation from published Yandex Cloud Kazakhstan prices; the cluster size, price, conversion and acquisition cost are assumptions. Nothing is measured.
15. **Where is the growth loop?** A renter shares a listing's monthly cost with a tagged link that opens without login. We have no verified conversion rate for shares.
16. **How fast do you ship feedback?** Two reviewers requested map search. It is live. We lack the timestamps for three complete cycles under 24 hours.

## AI process and orchestrator (AI & Agent Systems)

17. **Did your orchestrator build this repository?** Most work used interactive sessions. The Telegram and Codex workflow also contributed changes, including PRs #152 and #154.
18. **Has the orchestrator completed a real run?** Codex passed QA and pushed the branch for #152. A human finished PR publication after a timeout. PR #154 records a passing local DEV smoke test.
19. **Then how do you know it works?** The PR reports cover real runs. Automated tests and local rollback drills cover failure paths.
20. **What stops a runaway loop?** 3 USD per run, a turn and cost cap per node, at most 2 QA retries, then escalation to a human.
21. **Who decides the next step?** Code in `orchestrator/graph.py`. A model fills a node; it does not choose the edge.
22. **Is the agent sandboxed?** Model calls and tests run in a container with no capabilities, a read-only filesystem, only the worktree mounted and no network except the Anthropic API. Escape attempts were blocked. It shares the host kernel, and the model can read its own API credential.
23. **What happens at deploy?** The images are built and rolled out to the DEV namespace of a local cluster, with a migration and a smoke check, and rolled back on failure. A human approval promotes the same images to PROD. DEV rollout and rollback were drilled by hand; PROD promotion only with fakes.
24. **What does one feature cost with your pipeline?** The PRs report token usage and retries. Subscription billing gives us no reliable amount in dollars for one feature.
25. **Can you trigger it from your phone?** A text request in Telegram launched the Codex workflow. Voice support still needs a live run.
26. **Which skills did you use?** 12 open-source ones with sources and recorded use, plus 3 custom. Several are design and copy skills; the inventory says what each did.
27. **What do your custom skills do?** One checks cost and booking invariants, one looks for contract drift, one builds a read-only incident packet.
28. **How do you stop an agent from shipping bad code?** CI: lint, strict types, tests, browser tests, contract drift, secret scan, static analysis, image scan. Branch protection is not available on this repository, so merging is a human rule.
29. **Who contributed commits?** Three GitHub accounts have commits on main. Each speaker should link their own contributions.

## Development (Full-Stack & API)

30. **Why one OpenAPI contract?** The API generates it, the web client's types are generated from it, and CI fails if either is stale.
31. **How do you prevent a double booking?** A partial unique index allows one confirmed viewing per slot, so the database rejects the second request. A concurrency test covers it.
32. **How is the monthly total computed?** `backend/app/costs.py`, pure functions. Unknown utilities stay unknown and are flagged.
33. **How does geo search work?** Distance filter, sort and paging run in SQL. The first version loaded every row into the API and ran out of memory under load.
34. **Which external APIs?** OpenStreetMap (Nominatim and Overpass, counted once), Telegram Bot API and Google OAuth, through one client with timeouts, retries with jitter and a circuit breaker.
35. **What happens when one of them is down?** The breaker opens after 5 failures and the feature degrades; the rest of the app keeps working. Tested with fakes, and seen once live: Overpass returned 502 and nearby places showed as unavailable.
36. **How is login secured?** Argon2id password hashes and JWT access tokens, with stricter rate limits on auth routes.
37. **Is the Kazakh interface checked?** No native speaker has reviewed the Kazakh or Russian strings. Telegram messages are English only.
38. **What is missing from the Airbnb core?** Real money: the escrow is a sandbox with no payment provider. The suggested rent follows a stated rule on demand and days listed, not a fitted model, and never changes a price by itself. There is no requested state, no admin to settle disputes and no price history in the UI.
39. **How does password recovery work?** The answer is the same whether or not an address has an account. The link carries a random token that works once, for a limited time; only its hash is stored, and a reset ends earlier sessions. Mail has been caught by a local test inbox, never delivered by a real provider.
40. **What did the security audit find?** Nine issues fixed first, three of them High, then nine more. The one open High, agents running unsandboxed, is now closed for model calls and tests, with a Medium risk left. An AI agent did the audit.
41. **Does the product use AI?** Yes, one feature. A rental advisor on the listing page and over search results sends the renter's question and public listing figures to the OpenAI Responses API and labels the answer as AI-written. It is off until a key is set, it limits questions per account and per hour, and we have never run it against the real API, so we can make no claim about answer quality or cost.

## Infrastructure and load (Platform, SRE & Load)

42. **Where is it deployed?** At https://turaq.com.kz (checked on 17 December), with a Let's Encrypt certificate. Our drills and load tests ran on a local kind cluster, not on that server.
43. **Why not the cloud?** A .kz name needs hosting in Kazakhstan, so the AWS target does not fit. Its Terraform is validated but was never planned or applied.
44. **Is your TLS rated A+?** SSL Labs awarded A on 17 December. The screenshot is in `docs/infra/tls-proof.png`. The VPS lacked HSTS when checked.
45. **What happens if an API pod dies?** In the drill, 70 of 70 requests were answered and a new pod was ready after 15.4 s.
46. **And the database?** One pod. Losing it failed 29 of 51 requests at first and 2 of 51 after a fix. It is not highly available.
47. **Are backups safe?** A daily dump and a tested restore, 20.2 s for 8 tables, but the backup sits on the same node.
48. **How fast is an alert?** The local drill took 110 seconds to reach a mock phone. The team reported a separate Telegram alert without a verified delivery time.
49. **Does the on-call helper use an LLM?** Not in any run. It collects evidence with rules and has read-only access.
50. **Do you have RED and USE dashboards?** Rate, errors, duration and database pool, yes. A node USE dashboard, no.
51. **How do you get 100K users from a laptop?** Little's Law: 10% of users in the peak hour with 300 s sessions gives 833 concurrent virtual users. That is an assumption about traffic, not 100K real users.
52. **What passed?** On 17 December, on current code: 1K, 5K and 10K, with p95 under 100 ms. 25K missed the 2 s p95 limit at 2.5 s with 0.05% errors (on 12 December it passed once in three runs). 50K, 75K and 100K fail at 6.9, 11.7 and 11.1 s, with errors at or below 2.5%.
53. **What is the bottleneck now?** Probably API CPU: from 25K the pods sit at their 1 CPU limit with the autoscaler at its maximum of 3. We have not tested it by raising either, and k6 competes for the same CPU.
54. **What did the tests find?** Password-hash memory, a geo query loading all rows, allocator memory, database connection exhaustion and too many requests in flight.
55. **Are your numbers repeatable?** Only partly: one run per tier on one laptop. Up to 10K the 12 and 17 December runs agree on throughput and on p95 under 100 ms; from 25K the later run is slower, and we have not isolated why.
56. **Did you measure the browser under load?** Yes, 2 Chromium users at every tier on 17 December. 1K and 5K pass (at 5K LCP avg 1.04 s, INP avg 76 ms); from 10K the shared laptop is saturated and API p95 is over 2 s. Each tier has only 5 to 12 page loads, so we do not quote browser percentiles.
57. **What would you do first with a budget?** Rerun the load tiers against the public server from a separate machine, and add off-site backups.

## Deadline and submission

58. **Is the repository public?** Yes.
59. **What is the weakest part of the project?** We still need one more verified external user and a complete D7 cohort. We also lack the timestamps for three feedback releases.
60. **What did the sandbox escrow prove?** Only the state machine: allowed transitions, idempotency keys, row locks and an append-only log. No money moves and no payment provider is connected, and every response says so.
61. **How is the price advice calculated?** Median and quartiles of active listings with the same city and room count, the district first, nothing below 5 comparables. Then: +5% if viewing requests are over 1.5 times the comparable average, -5% if none, -3% or -6% after 30 or 60 days, capped at 10%. No model.
62. **Why are reviews hidden at first?** So one side cannot answer the other's rating. They show when both are in, or after 14 days.
