# Load test report

Issue #24. Measured on 2026-12-12. All raw k6 output, summaries and pod samples are in [`results/cluster-2026-12-12/`](results/cluster-2026-12-12/). Tier maths is in [`METHOD.md`](METHOD.md).

## Result in one paragraph

On a local kind cluster the API handles the 1K, 5K and 10K tiers with no failed requests after three fixes found by these tests. The 25K tier is the first to miss the limits (1.08% errors, p95 2.18 s). At 50K and above the system fails: the API runs out of PostgreSQL connections. No tier has been run against a public or managed deployment.

## Environment (read before quoting a number)

| Item | Value |
|---|---|
| Host | One Windows 11 laptop, 8 logical CPUs, 15.8 GB RAM |
| Cluster | kind, single node; Docker Desktop with 7.66 GiB |
| Namespace | `turaq-dev`: API HPA 2 to 3 pods, limit 1 CPU each; one PostgreSQL pod |
| Load generator | k6 on the same laptop, so it competes with the system for CPU |
| Traffic path | k6 → ingress-nginx (TLS) → API → PostgreSQL |
| Rate limits | Lifted on the dev ingress for all runs except A; restored afterwards |
| Shape | 20 s ramp (15 s for the hybrid run), 60 s hold, personas 60/25/10/5 |
| Repeats | One run per configuration. The database grows by 30 listings per run |

## The seven tiers

All seven rows use the same configuration, with every fix below applied. Pass line: at most 5% errors and p95 at most 2 s (the k6 thresholds themselves are stricter: 1% errors, search p95 500 ms).

| Target users | VUs (protocol + browser) | Requests | RPS | p50 ms | p95 ms | p99 ms | Errors | API pods | Peak CPU per API pod (m) | Peak memory per API pod (Mi) | Peak PostgreSQL CPU (m) | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1,000 | 8 + 0 | 577 | 5.9 | 12 | 54 | 61 | 0.00% | 2 | 431 | 202 | 29 | Pass |
| 5,000 | 42 + 0 | 2,927 | 30.3 | 13 | 54 | 62 | 0.10% | 3 | 239 | 226 | 88 | Pass |
| 10,000 | 83 + 0 | 5,674 | 57.7 | 17 | 121 | 504 | 0.00% | 3 | 779 | 270 | 207 | Pass |
| 25,000 | 208 + 0 | 9,968 | 100.7 | 94 | 2,183 | 2,970 | 1.08% | 3 | 1,003 | 306 | 499 | **Fail** (p95) |
| 50,000 | 417 + 0 | 8,359 | 79.1 | 2,191 | 7,179 | 9,299 | 29.20% | 3 | 959 | 326 | 642 | **Fail** |
| 75,000 | 625 + 0 | 10,277 | 99.4 | 1,827 | 16,500 | 35,906 | 48.48% | 3 | 998 | 344 | 689 | **Fail** |
| 100,000 | 833 + 0 | 9,383 | 88.7 | 1,003 | 29,259 | 32,880 | 51.77% | 3 | 1,000 | 333 | 716 | **Fail** |

VUs are concurrent virtual users from Little's Law, not the target user count. CPU, memory and pod figures come from samples taken every 15 to 20 s, so short peaks can be missed.

**Cost:** 0 spent; everything ran on the laptop. A cloud cost per tier has not been estimated.

## Browser users and Core Web Vitals

5K tier with 42 protocol VUs and 2 headless Chromium users at the same time.

| Metric | Average | p95 |
|---|---|---|
| LCP | 623 ms | 887 ms |
| FCP | 623 ms | 887 ms |
| INP | 46 ms | 67 ms |
| CLS | 0.076 | 0.082 |
| TTFB | 65 ms | 124 ms |

Browser checks: 58 of 58 passed. Protocol side of the same run: 2,755 requests, 0.07% errors, p95 226 ms. Browser users were run at this tier only.

An earlier browser run is **discarded**: the web image in the cluster was still a placeholder page, which the failing checks exposed.

## Run A: rate limit on

1K tier with the ingress limits on (`limit-rps: 20` and `limit-connections: 20` per client IP): 580 requests, 1 failure, p95 63 ms. On kind every client shares one IP, so this limit would cap all higher tiers.

## Bottlenecks found and fixed

| # | Symptom | Cause | Change | Before | After |
|---|---|---|---|---|---|
| 1 | API pods OOMKilled at 5K (#51, PR #52) | Argon2 library default of 64 MiB per hash, unbounded across request threads | OWASP minimum (19 MiB) and at most 2 hashes per process | 5K: 79.54% errors, p95 1,200 ms | 5K: 0.00%, p95 68 ms |
| 2 | OOMKilled again at 10K (#54, PR #55) | Geo search loaded every matching row into the API process | Distance filter, sort and pagination in SQL | 10K: 13.71%, p95 2,491 ms | 10K: 5.45%, p95 993 ms |
| 3 | Still OOMKilled during the 10K ramp | glibc keeps one memory arena per thread | `MALLOC_ARENA_MAX=2` | 10K: 5.45%, peak 448 Mi | 10K: 0.00%, p95 121 ms, peak 270 Mi |

Each configuration was run once, and applying `MALLOC_ARENA_MAX` also restarted the pods, so treat fix 3 as measured once, not isolated beyond doubt.

Raising the memory limit from 384 to 512 MiB (run `10K-limit512`) did **not** fix bottleneck 2: errors went from 17.09% to 13.71% and p95 got worse. The limit stays at 512 MiB as headroom.

![Grafana RED and USE panels over the load window](results/cluster-2026-12-12/grafana-load-window.png)

## Next bottleneck: database connections (open, #48)

At 50K and above the API returns 500. PostgreSQL logged `too many clients already` (6,272 lines) and the API logged `OperationalError`. Each uvicorn worker may open 30 connections (`pool_size=10`, `max_overflow=20`). In dev that is 3 pods × 2 workers × 30 = 180 against `max_connections = 100`; production allows 6 pods, so up to 360. API pods also restarted during these tiers (up to 3 times each; Kubernetes recorded failed liveness probes), so connection exhaustion is the first cause found, not necessarily the only one. Planned fix: PgBouncer, then rerun 50K.

## Not measured

- Any tier on a public or managed cluster, or with load from a separate machine.
- Browser metrics at tiers other than 5K.
- Long soak runs. Each hold is 60 s.
