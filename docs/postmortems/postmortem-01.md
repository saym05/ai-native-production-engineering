# Postmortem 01: API pods OOMKilled in a loop at the 5K and 10K tiers

Blameless. Date: 2026-12-12. Issues: #51, #54. Fixes: PR #52, PR #55, PR #56.

**Scope.** This happened under load test on the local kind cluster (`turaq-dev`). No real user was
affected and there is no production deployment. It is written up because the same defects would
have taken down a production API.

## Impact

| Tier | Failed requests | p95 | Pods |
|---|---|---|---|
| 5K (42 virtual users) | 79.54% (2,006 of 2,522) | 1,200 ms | API containers OOMKilled and restarted repeatedly |
| 10K (83 virtual users), after the first fix | 17.09% at 384 MiB, 13.71% at 512 MiB | 1,109 ms and 2,491 ms | OOMKilled again |

Raw output: [`../load-testing/results/cluster-2026-12-12/`](../load-testing/results/cluster-2026-12-12/)
(`5K-before-fix-oomkilled.txt` has the `OOMKilled`, exit code 137 pod descriptions).

## Cause

Three separate things consumed memory. Each one alone was enough to reach the limit under load.

1. **Password hashing.** Argon2 ran with library defaults, 64 MiB per hash, and nothing limited how
   many request threads hashed at once. Idle memory was about 190 MiB against a 384 MiB limit, so
   three concurrent registrations could exceed it.
2. **Geo search.** A radius search loaded every matching listing into Python to compute distance,
   sort and paginate. Memory per request grew with the size of the table, which the tests
   themselves kept growing.
3. **glibc arenas.** With about 40 request threads per worker, per-thread arenas held on to freed
   memory.

The cascade: a pod is killed, its share of traffic moves to the others, which then receive more
concurrent requests and are killed too. Restarting pods take tens of seconds to import and start,
so capacity fell while load stayed the same.

## Timeline (UTC, 2026-12-12)

| Time | Event |
|---|---|
| 11:35:23 | 5K run starts |
| 11:37:01 | 5K run ends: 79.54% failed |
| 11:38:10 | Pod state captured: containers `OOMKilled`, exit 137 |
| 11:38:12 | Issue #51 opened (hashing memory) |
| 11:41:53 | PR #52: OWASP minimum Argon2id (19 MiB), at most 2 concurrent hashes per process; test seen failing first |
| 11:41:55 | 5K rerun on the fixed image: 0.00% failed, p95 68 ms |
| 11:44:20 | 10K run: 17.09% failed, OOMKilled again |
| 11:49:34 | 10K with the limit raised to 512 MiB: 13.71% failed, p95 worse. The limit was not the problem |
| 11:49:46 | PR #52 merged |
| 11:51:54 | Issue #54 opened (geo search loads all rows) |
| 11:55:31 | PR #55: filter, sort and pagination in SQL |
| 11:56:17 | 10K rerun: 5.45% failed, p95 993 ms, peak 448 MiB |
| 12:05:05 | PR #55 merged |
| 12:05:55 | 10K with `MALLOC_ARENA_MAX=2`: 0.00% failed, p95 121 ms, peak 270 MiB |
| 12:38:57 | PR #56 merged: memory settings and the load report |

## Detection

The load test found it. No alert did: the alert rules were not loaded into Prometheus at the time,
and nothing watched container restarts. In production the first signal would have been users.

## What went well

- The pod state was captured before pods were replaced, so `OOMKilled` was proven, not guessed.
- Each fix was measured by rerunning the same tier.
- Raising the memory limit was tested and recorded as insufficient instead of being kept as a fix.

## What went badly

- A library default was used on a memory-constrained service without sizing it.
- An endpoint had no bound on rows read, and the tests used too few rows to show it.
- Fix 3 was applied together with a pod restart and measured once, so its effect is not isolated.
- Restarts were visible only to someone watching `kubectl`.

## Actions

| Action | Type | State |
|---|---|---|
| OWASP Argon2id parameters and bounded concurrency | prevent | done, PR #52 |
| Geo filter, sort and pagination in SQL, with a regression test | prevent | done, PR #55 |
| `MALLOC_ARENA_MAX=2`, limit 512 MiB, request 256 MiB | mitigate | done, PR #56 |
| Load alert rules into Prometheus and route them to the on-call helper | detect | done on the local cluster, [../infra/alerting.md](../infra/alerting.md) |
| Alert on container restarts and `OOMKilled` (needs kube-state-metrics) | detect | open |
| Bound request concurrency in the API to what its pool and memory can carry | prevent | open, see the 50K section of the load report |
| Run a small load tier in CI or before each release | prevent | open |
