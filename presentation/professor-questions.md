# Likely individual questions

The Q&A checks personal contribution, so each answer must come from the person who built that part. Answers below are either general method (safe to say as written) or a slot marked VERIFY, which the owner fills from the repository. Do not memorise an answer you cannot explain.

## Product (Product & Growth Lead)

1. How do your interviews follow the Mom Test?
   Method: we asked about the last time the problem happened, what it cost, and what they use now; we never pitched or asked "would you use". VERIFY: interview count, one quote, and one commitment you got (call, intro, deposit).
2. Which assumption did the interviews kill, and what changed in the spec?
   VERIFY: name it and the PR or spec diff.
3. Why this reference product and these three competitors?
   VERIFY: selection reason and the gap.
4. Why can't someone get the same result from ChatGPT in 30 seconds?
   VERIFY: the state, integration or real-time action the product owns.
5. What does one active user cost you at 10K users, and what is the margin?
   Method: LLM tokens + external APIs + infrastructure per active user, compared with ARPU. VERIFY: numbers from unit-economics.md.
6. Show one feedback-to-ship cycle under 24 hours.
   VERIFY: feedback timestamp, Issue, PR merge time, CHANGELOG entry.

## Development (Full-Stack & API Lead, AI & Agent Systems Engineer)

7. Why OpenAPI as the source of truth, and what happens on drift?
   Method: frontend types and validators are generated from openapi.yaml, so a mismatch fails CI instead of failing in production. VERIFY: the CI job name.
8. How do you protect against a failing external API?
   Method: timeouts, retries with exponential backoff and jitter, a circuit breaker, and a fallback; CI uses deterministic mocks. VERIFY: which API, the timeout value and breaker thresholds.
9. Walk through your orchestrator graph. What stops a runaway loop?
   Method: QA failure returns to Dev only while the retry budget lasts; then it escalates to a human. Hard token or cost caps end the run. VERIFY: framework used, budget values, where run state is stored.
10. What does one feature cost to build with your pipeline?
    VERIFY: $/feature from run logs.
11. Show the phone-triggered run.
    VERIFY: Issue number, PR, run log, DEV URL, screenshots.
12. What do your custom skills do that public ones did not?
    VERIFY: skill names, trigger rule, one usage.
13. What does your test pyramid look like and what runs on each PR?
    VERIFY: counts per level and the gates (lint, types, tests, E2E, secret scan, SAST).
14. Security: how do you prevent IDOR and leaked secrets?
    Method: object-level authorization checks on every resource route, secrets only in a secrets manager, gitleaks in CI and pre-commit. VERIFY: what the red-team or security agent found.

## Infrastructure (Platform, SRE & Load Lead)

15. How does the HPA decide to scale, and what are the limits?
    Method: it compares observed metrics (CPU or custom) against a target per pod and changes the replica count between min and max. VERIFY: metric, target, min, max.
16. Why connection pooling, and what breaks without it?
    Method: each pod opens its own database connections; at high replica counts Postgres hits max_connections. A pooler such as PgBouncer multiplexes many client connections over a few server connections. VERIFY: pool mode and sizes.
17. Explain Little's Law with your own test numbers.
    Method: L = λ × W. Concurrent users equal arrival rate times average time in the system. VERIFY: arrival rate, session time and resulting VUs for the 100K tier.
18. Is 100,000 users the same as 100,000 browsers?
    No. 100K is the target user population. Concurrency comes from Little's Law, and most load at high tiers is protocol VUs, with a smaller set of real browsers measuring LCP and INP. VERIFY: the split you used.
19. What was your main bottleneck and how do you know the fix worked?
    VERIFY: before and after p95 or error rate, with the dashboard screenshot.
20. What happens when a production pod dies?
    Method: readiness probe removes it from the service, the ReplicaSet replaces it, PDB keeps a minimum available during disruptions, and the alert fires if the SLO breaks. VERIFY: chaos drill result and alert time.
21. How does a trace move through the system?
    Method: trace_id propagates as a W3C traceparent header from ingress to API to database and queue spans; logs carry the same trace_id. VERIFY: a trace screenshot.
22. How much does the infrastructure cost idle vs at peak?
    VERIFY: finops.md.

## Team

23. What did you personally build?
    Each person: two Issues and PRs they authored, and one decision they made. VERIFY with `git shortlog -sn` and Issue assignees.
