# Load test report

Issues #24 and #82. Latest run: 2026-12-17. Earlier runs: 2026-12-12 and 2026-12-13, kept below unchanged. Tier maths is in [`METHOD.md`](METHOD.md).

## Run of 2026-12-17, current main

The existing suite, unchanged, against `main` at `821d0db` on the local kind cluster. Two passes over all seven tiers on the same afternoon: first protocol load only (16:57 to 17:17, UTC+5), then the same tiers with 2 headless Chromium users beside it (17:17 to 17:36). One run per tier and pass. Raw output, samples, events and `summary.json`: [`results/rerun-2026-12-17/`](results/rerun-2026-12-17/).

**Result.** Protocol only: 1K, 5K and 10K pass with p95 under 100 ms. 25K fails on latency (p95 2.5 s against a 2 s limit) with 0.05% errors. 50K, 75K and 100K fail with p95 of 6.9, 11.7 and 11.1 s; errors stay at or below 2.5% and no API container restarted. With browser users on the same laptop the host is saturated from 10K, and only 1K and 5K stay inside the pass line.

Pass line, same as before: at most 5% errors and p95 at most 2 s. The k6 thresholds are stricter (1% errors, search p95 500 ms) and are shown in their own column. Nothing was relaxed.

### Protocol load only

This is the capacity measurement.

| Target users | VUs | Requests | RPS | p50 ms | p95 ms | p99 ms | Errors | API pods | Peak CPU per API pod (m) | Peak memory per API pod (Mi) | Peak PostgreSQL CPU (m) | DB connections, max total / active | Host CPU avg / max | Restarts in window | Pass line | k6 thresholds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1,000 | 8 | 607 | 6.1 | 20 | 60 | 74 | 0.00% | 3 | 46 | 235 | 58 | 6 / 1 | 34% / 85% | 0 | Pass | pass |
| 5,000 | 42 | 2,894 | 29.4 | 24 | 77 | 169 | 0.00% | 2 to 3 | 723 | 256 | 205 | 13 / 1 | 50% / 53% | 0 | Pass | pass |
| 10,000 | 83 | 5,659 | 57.8 | 29 | 92 | 192 | 0.02% | 3 | 450 | 280 | 328 | 17 / 2 | 41% / 66% | 0 | Pass | pass |
| 25,000 | 208 | 9,149 | 92.8 | 183 | 2,496 | 3,071 | 0.05% | 3 | 1,000 | 297 | 559 | 51 / 7 | 58% / 80% | 0 | **Fail** | fail |
| 50,000 | 417 | 8,081 | 76.4 | 3,351 | 6,924 | 9,112 | 0.02% | 3 | 1,001 | 355 | 504 | 51 / 4 | 72% / 87% | 0 | **Fail** | fail |
| 75,000 | 625 | 6,245 | 58.2 | 7,639 | 11,725 | 13,105 | 2.47% | 3 | 1,001 | 360 | 477 | 51 / 5 | 76% / 93% | 0 | **Fail** | fail |
| 100,000 | 833 | 8,281 | 78.5 | 8,089 | 11,103 | 12,288 | 2.22% | 3 | 1,003 | 381 | 466 | 51 / 2 | 82% / 91% | 0 | **Fail** | fail |

### Protocol load with 2 browser users

At the upper tiers this mostly measures the laptop: average host CPU was 90 to 94% from 10K up.

| Target users | VUs | Requests | RPS | p50 ms | p95 ms | p99 ms | Errors | API pods | Peak CPU per API pod (m) | Peak memory per API pod (Mi) | Peak PostgreSQL CPU (m) | DB connections, max total / active | Host CPU avg / max | Restarts in window | Pass line | k6 thresholds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1,000 | 8 + 2 | 545 | 5.6 | 38 | 110 | 215 | 0.00% | 3 | 122 | 320 | 136 | 51 / 1 | 52% / 96% | 0 | Pass | pass |
| 5,000 | 42 + 2 | 2,567 | 25.8 | 77 | 659 | 1,431 | 0.04% | 2 to 3 | 999 | 319 | 407 | 51 / 2 | 79% / 100% | 0 | Pass | fail |
| 10,000 | 83 + 2 | 3,415 | 34.5 | 473 | 3,287 | 5,413 | 0.06% | 3 | 882 | 319 | 706 | 51 / 4 | 90% / 100% | 0 | **Fail** | fail |
| 25,000 | 208 + 2 | 3,109 | 31.4 | 2,682 | 16,798 | 24,475 | 24.67% | 3 | 950 | 334 | 468 | 53 / 2 | 91% / 100% | 1 | **Fail** | fail |
| 50,000 | 417 + 2 | 5,166 | 49.6 | 5,311 | 14,078 | 19,700 | 17.79% | 3 | 993 | 390 | 452 | 53 / 3 | 94% / 100% | 0 | **Fail** | fail |
| 75,000 | 625 + 2 | 6,106 | 57.8 | 8,092 | 14,702 | 17,269 | 22.76% | 3 | 1,000 | 368 | 554 | 54 / 2 | 94% / 100% | 0 | **Fail** | fail |
| 100,000 | 833 + 2 | 8,122 | 76.4 | 5,454 | 22,989 | 26,968 | 47.85% | 3 | 1,002 | 387 | 459 | 54 / 3 | 92% / 100% | 1 | **Fail** | fail |

How to read the columns. CPU, memory, pods and connections come from samples taken every 10 to 20 s or slower under load, so short peaks can be missed. API pods is the range seen in the samples; the autoscaler often carried 3 pods over from the previous run. Total connections include idle pooled ones left open by earlier tiers, so the active count is the better measure of work. Restarts are containers killed by a failed liveness probe inside that tier's window, from Kubernetes events ([`api-events.txt`](results/rerun-2026-12-17/api-events.txt)).

### Core Web Vitals under load

Real headless Chromium, with the 5 to 10 s think time (first run of the script in this form). Each tier has only 5 to 12 page journeys, so a p95 here is close to the slowest single observation.

| Target users | Page journeys (n) | LCP avg / p95 ms | FCP avg / p95 ms | INP avg / p95 ms | CLS avg / p95 | TTFB avg / p95 ms | Browser checks | `checks > 95%` |
|---|---|---|---|---|---|---|---|---|
| 1,000 | 12 | 944 / 1,253 | 823 / 1,111 | 57 / 64 | 0.046 / 0.052 | 62 / 108 | 24/24 | pass |
| 5,000 | 11 | 1,040 / 1,296 | 915 / 1,188 | 76 / 152 | 0.043 / 0.050 | 70 / 110 | 22/22 | pass |
| 10,000 | 9 | 1,773 / 2,928 | 1,605 / 2,694 | 63 / 88 | 0.052 / 0.055 | 394 / 1,198 | 18/18 | pass |
| 25,000 | 6 | 1,771 / 2,455 | 1,465 / 2,077 | 74 / 149 | 0.028 / 0.055 | 306 / 621 | 10/12 | **fail** |
| 50,000 | 7 | 1,539 / 2,060 | 1,398 / 1,939 | 47 / 64 | 0.026 / 0.052 | 398 / 922 | 12/12 | pass |
| 75,000 | 6 | 1,679 / 2,749 | 1,466 / 2,432 | 50 / 64 | 0.014 / 0.020 | 415 / 1,192 | 12/12 | pass |
| 100,000 | 5 | 1,399 / 2,038 | 1,182 / 1,728 | 59 / 78 | 0.014 / 0.017 | 262 / 573 | 6/10 | **fail** |

Vitals are recorded for pages that rendered. A journey that never reached the listing page shows up in the checks column (25K and 100K), not as a slow LCP.

### Bottlenecks seen in this run

1. **API CPU.** From 25K up (protocol) the API pods reach their 1 CPU limit with the autoscaler already at its maximum of 3 pods. In that pass PostgreSQL peaked at 0.56 of a core and had at most 7 active connections in the samples.
2. **Admission limit.** When requests queue for more than 10 s the app answers 503 by design (`backend/app/admission.py`).
3. **No ready pods under CPU starvation.** In the hybrid pass, readiness probes on `/readyz` and liveness probes on `/healthz` timed out; containers were killed at 25K and 100K. Ingress status codes survive for 75K and 100K ([`ingress-status-codes.json`](results/rerun-2026-12-17/ingress-status-codes.json)): of 4,909 responses with status 503, 3,280 were produced by ingress-nginx with no upstream to send to and 1,629 came from the app after at least 9 s of waiting. Logs for the earlier tiers had rotated, so this split is not claimed for them.
4. **The test bench itself.** k6, two Chromium users and the whole cluster share 8 logical CPUs.

Not changed in this run, recommended next: give the probes a longer timeout or their own capacity, raise the pod limit on hardware that has the cores, and repeat from a separate load generator.

### Compared with 2026-12-12

Protocol load only, same laptop, same scripts.

| Target users | RPS, 12 Dec | RPS, 17 Dec | p95 ms, 12 Dec | p95 ms, 17 Dec | Errors, 12 Dec | Errors, 17 Dec |
|---|---|---|---|---|---|---|
| 1,000 | 6.1 | 6.1 | 55 | 60 | 0.00% | 0.00% |
| 5,000 | 28.9 | 29.4 | 58 | 77 | 0.07% | 0.00% |
| 10,000 | 58.0 | 57.8 | 65 | 92 | 0.02% | 0.02% |
| 25,000 | 107.9 | 92.8 | 1,555 | 2,496 | 0.04% | 0.05% |
| 50,000 | 96.4 | 76.4 | 5,119 | 6,924 | 0.02% | 0.02% |
| 75,000 | 89.4 | 58.2 | 8,061 | 11,725 | 0.03% | 2.47% |
| 100,000 | 84.4 | 78.5 | 11,103 | 11,103 | 0.74% | 2.22% |

Up to 10K the throughput is the same and p95 is 5 to 27 ms higher. From 25K up this run is slower. The cause is not isolated: the code changed (`a498527` to `821d0db`), the database is larger (1,830 listings at the start of this run, 2,280 at the end), the 12 December table was measured with full tracing and this run with 10% sampling, and each number is a single run on a shared laptop.

![p95 by tier](results/rerun-2026-12-17/p95.svg)

![Requests per second by tier](results/rerun-2026-12-17/rps.svg)

![Error rate by tier](results/rerun-2026-12-17/errors.svg)

### Conditions and safety

- Host: Windows 11 laptop, 8 logical CPUs, 15.8 GB RAM; kind single node in Docker Desktop with 7.66 GiB; k6 2.4.0.
- Path: k6 → ingress-nginx (TLS) → API → PgBouncer → PostgreSQL, namespace `turaq-dev`. Production was not touched.
- External APIs off (`TURAQ_EXTERNAL_APIS_ENABLED=false`).
- 20 s ramp and 60 s hold for protocol users, personas 60/25/10/5, think time 3 s on average.
- The per-IP rate limits on the dev ingress were lifted by `scripts/ops/load-cluster.sh` for each tier and restored by its trap after each tier.
- Free host memory was checked every 15 s with a stop at 400 MB. It was not reached.
- The dev database was copied aside before the run and put back afterwards.
- **Cost:** 0 spent; everything ran on the laptop. Cloud cost estimates are in [`../infra/finops.md`](../infra/finops.md).

### Reproduce

Git Bash, from the repository root, with Docker Desktop and the `turaq` kind cluster running. Back up the dev database first: the run adds listings and accounts.

```bash
docker build -t turaq-api:821d0db backend
docker build -t turaq-web:821d0db frontend
kind load docker-image turaq-api:821d0db turaq-web:821d0db --name turaq

K="kubectl --context kind-turaq -n turaq-dev"
$K set image deploy/api api=turaq-api:821d0db
$K set image deploy/worker worker=turaq-api:821d0db
$K set image deploy/web web=turaq-web:821d0db
$K rollout status deploy/api
$K exec deploy/api -- alembic upgrade head

# protocol load only, all seven tiers (about 20 minutes)
OUT_DIR=./load-out BROWSER_VUS=0 bash scripts/ops/load-cluster.sh protocol 1K 5K 10K 25K 50K 75K 100K
# the same with 2 headless Chromium users (about 20 minutes)
OUT_DIR=./load-out BROWSER_VUS=2 bash scripts/ops/load-cluster.sh hybrid 1K 5K 10K 25K 50K 75K 100K
```

The run reported here called the same script one tier at a time from a scratch wrapper that added the memory check; the wrapper is not part of the repository.

# Earlier runs (2026-12-12 and 2026-12-13)

Measured on 2026-12-12 and 2026-12-13. All raw k6 output, summaries and pod samples are in [`results/cluster-2026-12-12/`](results/cluster-2026-12-12/).

## Result in one paragraph

On a local kind cluster, with the final code, all seven tiers from 1K to 100K ran with under 1% errors. Latency is what fails: p95 stays within 2 s up to 25K and reaches 5 s at 50K, 8 s at 75K and 11 s at 100K. The 25K pass is not stable: two earlier runs of the same fix missed the limit (2.9 and 3.3 s). Getting there took five fixes found by these tests; the first full run had failed from 25K with up to 52% errors. No tier has been run against a public or managed deployment.

**Which numbers to trust.** The seven-tier table below is the reliable set: protocol load only, measured before the pricing, review, escrow and worker changes (#83, #84). A later run on the final code with browser users at every tier is [reported separately](#hybrid-run-on-the-final-code-contaminated) and its latency and error figures are contaminated by the load generator. The one clean check of the final code, 25K without browsers, did not pass.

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
| Repeats | One run per configuration unless a table says otherwise. The database grows by 30 listings per run |

## The seven tiers, final code

`main` with PgBouncer and the admission limit, one run per tier in one session, 2026-12-12. Pass line: at most 5% errors and p95 at most 2 s (the k6 thresholds themselves are stricter: 1% errors, search p95 500 ms). Raw output: [`results/final-2026-12-12/`](results/final-2026-12-12/).

| Target users | VUs | Requests | RPS | p50 ms | p95 ms | p99 ms | Errors | API pods | Peak CPU per API pod (m) | Peak memory per API pod (Mi) | Peak PostgreSQL CPU (m) | Pod restarts | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1,000 | 8 | 593 | 6.1 | 15 | 55 | 64 | 0.00% | 2 | 46 | 221 | 56 | 0 | Pass |
| 5,000 | 42 | 2,850 | 28.9 | 16 | 58 | 73 | 0.07% | 3 | 526 | 233 | 110 | 0 | Pass |
| 10,000 | 83 | 5,710 | 58.0 | 20 | 65 | 119 | 0.02% | 3 | 392 | 266 | 231 | 0 | Pass |
| 25,000 | 208 | 10,569 | 107.9 | 149 | 1,555 | 2,069 | 0.04% | 3 | 1,002 | 316 | 519 | 0 | Pass (once in three runs) |
| 50,000 | 417 | 9,608 | 96.4 | 2,903 | 5,119 | 5,697 | 0.02% | 3 | 1,001 | 335 | 452 | 0 | **Fail** (p95) |
| 75,000 | 625 | 9,190 | 89.4 | 4,716 | 8,061 | 8,631 | 0.03% | 3 | 1,002 | 355 | 390 | 0 | **Fail** (p95) |
| 100,000 | 833 | 8,865 | 84.4 | 7,916 | 11,103 | 11,649 | 0.74% | 3 | 1,001 | 357 | 361 | 0 | **Fail** (p95) |

VUs are concurrent virtual users from Little's Law, not the target user count. CPU, memory and pod figures come from samples taken about every 10 to 20 s, so short peaks can be missed.

From 25K up, the API pods reach their 1 CPU limit while the autoscaler is already at its maximum of 3 pods, so API CPU is the likely next limit. It has not been tested by raising either number, and on one laptop more pods would compete with k6 for the same 8 CPUs.

**Cost:** 0 spent; everything ran on the laptop. Cloud cost estimates are in [`../infra/finops.md`](../infra/finops.md).

Database connections: PostgreSQL held at most 51 connections for this database in every tier (sampled from `pg_stat_activity`).

![p95 and error rate, first run against final run](results/before-after.svg)

## Hybrid run on the final code (contaminated)

All seven tiers again after #83 and #84, with 2 headless Chromium users beside the protocol load. Raw output: [`results/hybrid-2026-12-13/`](results/hybrid-2026-12-13/).

**Do not compare these latencies and errors with the table above.** The browser script had no think time, so the two users reloaded pages without pause and host CPU reached 97 to 100% even at 1K, where the earlier run stayed at 10 to 25%. A 5 to 10 s think time was added afterwards and has not been run.

| Users | RPS | p50 ms | p95 ms | Errors | Browser LCP avg / p95 ms | INP avg / p95 ms | Browser checks |
|---|---|---|---|---|---|---|---|
| 1,000 | 5.4 | 53 | 232 | 0.00% | 603 / 748 | 46 / 69 | 58/58 |
| 5,000 | 26.7 | 76 | 482 | 0.04% | 707 / 962 | 49 / 72 | 56/56 |
| 10,000 | 40.3 | 312 | 1,841 | 0.13% | 726 / 949 | 47 / 56 | 46/46 |
| 25,000 | 47.6 | 2,009 | 6,447 | 0.04% | 834 / 1,054 | 48 / 64 | 28/28 |
| 50,000 | 56.5 | 4,124 | 13,158 | 19.51% | 933 / 1,447 | 46 / 64 | 14/16 |
| 75,000 | 52.1 | 9,514 | 13,528 | 18.25% | 1,076 / 1,885 | 49 / 72 | 13/16 |
| 100,000 | 75.9 | 4,321 | 22,882 | 58.54% | 1,453 / 2,002 | 38 / 56 | 7/12 |

The browser figures are still real observations of the UI under load; at the upper tiers they rest on only 7 to 14 page journeys. One API pod was restarted at 100K by a failed liveness probe (exit code 0, not out of memory).

**Control run, final code, 25K, no browsers:** 89.8 RPS, p50 506 ms, p95 2,324 ms, p99 3,005 ms, errors 1.64% ([raw](results/hybrid-2026-12-13/control-25K/)). That misses the 2 s limit; the earlier code measured 107.9 RPS and 1,555 ms. It is one run, right after the hybrid run, on a database that had grown to about 1,800 listings, so the cause is not known. Docker Desktop stopped during the 50K control, so there is no 50K figure for the final code without browsers.

**Hardware limit.** The load generator, the browser users and the cluster share 8 logical CPUs. Higher tiers need the generator on a separate machine before any tuning result can be trusted.

## Browser users and Core Web Vitals

5K tier with 42 protocol VUs and 2 headless Chromium users at the same time, final code and the redesigned web app.

| Metric | Average | p95 |
|---|---|---|
| LCP | 705 ms | 896 ms |
| FCP | 705 ms | 896 ms |
| INP | 41 ms | 56 ms |
| CLS | 0.085 | 0.085 |
| TTFB | 85 ms | 180 ms |

Browser checks: 56 of 56 passed. Protocol side of the same run: 2,658 requests, 1 failed, p95 342 ms. Browser users were run at this tier only.

Two browser runs are **discarded**: one where the web image in the cluster was still a placeholder page, and one where the previous load script restored the ingress rate limits partway through.

## First full run (before PgBouncer and the admission limit)

Kept for comparison. Raw output: [`results/cluster-2026-12-12/`](results/cluster-2026-12-12/).

| Target users | VUs (protocol + browser) | Requests | RPS | p50 ms | p95 ms | p99 ms | Errors | API pods | Peak CPU per API pod (m) | Peak memory per API pod (Mi) | Peak PostgreSQL CPU (m) | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1,000 | 8 + 0 | 577 | 5.9 | 12 | 54 | 61 | 0.00% | 2 | 431 | 202 | 29 | Pass |
| 5,000 | 42 + 0 | 2,927 | 30.3 | 13 | 54 | 62 | 0.10% | 3 | 239 | 226 | 88 | Pass |
| 10,000 | 83 + 0 | 5,674 | 57.7 | 17 | 121 | 504 | 0.00% | 3 | 779 | 270 | 207 | Pass |
| 25,000 | 208 + 0 | 9,968 | 100.7 | 94 | 2,183 | 2,970 | 1.08% | 3 | 1,003 | 306 | 499 | **Fail** (p95) |
| 50,000 | 417 + 0 | 8,359 | 79.1 | 2,191 | 7,179 | 9,299 | 29.20% | 3 | 959 | 326 | 642 | **Fail** |
| 75,000 | 625 + 0 | 10,277 | 99.4 | 1,827 | 16,500 | 35,906 | 48.48% | 3 | 998 | 344 | 689 | **Fail** |
| 100,000 | 833 + 0 | 9,383 | 88.7 | 1,003 | 29,259 | 32,880 | 51.77% | 3 | 1,000 | 333 | 716 | **Fail** |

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

## Next bottleneck: database connections (#48)

At 50K and above the API returns 500. PostgreSQL logged `too many clients already` (6,272 lines) and the API logged `OperationalError`. Each uvicorn worker may open 30 connections (`pool_size=10`, `max_overflow=20`). In dev that is 3 pods × 2 workers × 30 = 180 against `max_connections = 100`; production allows 6 pods, so up to 360. API pods also restarted during these tiers (up to 3 times each; Kubernetes recorded failed liveness probes), so connection exhaustion is the first cause found, not necessarily the only one. The fix tried next was PgBouncer.

## PgBouncer: 50K before and after (#48)

PgBouncer (transaction pooling, 2 replicas, `default_pool_size=25`, `reserve_pool_size=5`, `max_db_connections=30` each) was put between the API and PostgreSQL. The only difference between "direct" and "pooled" is the API's database URL; image, limits, HPA and k6 script are the same. Runs were made with `scripts/ops/load-cluster.sh` on the environment above, 12:43 to 13:15 UTC. Raw output: [`results/pgbouncer-2026-12-12/`](results/pgbouncer-2026-12-12/). The laptop was shared with other agent sessions during these runs (host CPU samples range from 12% to 99%), so read small differences as noise.

**Verdict: 50K still fails, and in both repeats it failed harder with PgBouncer. The connection errors are gone; a second defect in the API is now the first limit.**

| 50K run | Path | Requests | RPS | p50 ms | p95 ms | p99 ms | Errors | `too many clients` lines | API `OperationalError` lines |
|---|---|---|---|---|---|---|---|---|---|
| 1 | direct | 5,408 | 51.1 | 2,538 | 30,001 | 35,285 | 42.38% | 479 | 407 |
| 1 | pooled | 4,275 | 40.4 | 1 | 57,456 | 60,000 | 63.77% | 0 | 0 |
| 2 | direct | 6,086 | 57.3 | 2,214 | 17,883 | 33,196 | 50.36% | 813 | 661 |
| 2 | pooled | 5,662 | 53.3 | 3 | 33,407 | 56,058 | 74.83% | 0 | 0 |

The direct baselines are worse than the 50K row in the table of seven tiers (29.20%). Those were single runs in an earlier session with a smaller database, so compare only rows measured back to back.

Lower tiers, direct and pooled back to back in one session:

| Tier | Path | Requests | RPS | p50 ms | p95 ms | p99 ms | Errors | `too many clients` lines |
|---|---|---|---|---|---|---|---|---|
| 10K | direct | 5,440 | 55.4 | 34 | 393 | 1,263 | 0.96% | 69 |
| 10K | pooled | 5,326 | 54.0 | 51 | 430 | 1,125 | 0.06% | 0 |
| 25K | direct | 7,765 | 77.9 | 659 | 3,247 | 7,405 | 36.14% | 2,708 |
| 25K | pooled | 6,512 | 65.0 | 1,079 | 4,400 | 6,382 | 0.05% | 0 |

At 25K PgBouncer turns a 36% error rate into 0.05%, at the price of higher latency; 25K still misses the 2 s p95 limit. An earlier pooled pair of runs gave p95 1,183 ms at 10K and 5,303 ms at 25K (`after-pgbouncer-lower`), so repeat-to-repeat spread on this laptop is large.

### Why 50K still fails

Ingress status codes for the 115 s window of each run ([`ingress-status-codes.txt`](results/pgbouncer-2026-12-12/ingress-status-codes.txt)):

| Run | 200 and 201 | 500 | 502 to 504 |
|---|---|---|---|
| 1 direct | 1,255 | 341 | 449 |
| 1 pooled | 1,549 | 7 | 2,617 |
| 2 direct | 3,022 | 785 | 2,172 |
| 2 pooled | 1,425 | 6 | 4,225 |

- Direct: many requests reach the API and get 500 because PostgreSQL refuses the connection.
- Pooled: requests wait instead. The API logs `TimeoutError` from its own pool (30 connections per worker, 30 s timeout), pods fail their liveness probe on `/healthz` and are restarted, and ingress answers 503 with no ready pod. Those instant 503s are why p50 is 1 to 3 ms.
- While this happens PostgreSQL shows many sessions `idle in transaction`, and at 25K PgBouncer shows clients waiting (`cl_waiting` 32 to 40) with all 25 server connections taken.

**Inferred cause, not yet proven:** synchronous endpoints keep a database transaction open while waiting for other work, request threads (about 40 per worker) queue for the app's 30 pooled connections, and `/healthz` is a synchronous function that needs a thread from the same queue. Follow-ups in the backend: make `/healthz` async, do not hold a session while hashing passwords, limit request concurrency to the pool size, then rerun 50K.

The pooled configuration is kept in both overlays: it removes a hard failure at 10K and 25K. It was applied and measured in `turaq-dev` only; `turaq-prod` was not redeployed.

## Admission limit: before and after (#48)

The cause inferred above was reproduced in a test (`backend/tests/test_concurrency.py`): a synchronous dependency keeps a pooled connection while its endpoint waits for a worker thread, and with 40 threads against 30 connections every thread can end up waiting for the pool. On the unchanged code all 24 test requests returned 500 after the pool timeout.

The fix admits at most 24 requests at once per process (below the pool of 30) and answers 503 after 10 s of waiting, makes `/healthz` async, and returns the connection before password hashing and external calls.

Order: before, after, before, after, each 25K then 50K, one session on the same laptop with PgBouncer in both cases. Another agent session was auditing code during part of the runs, so read small differences as noise. Raw output: [`results/admission-2026-12-12/`](results/admission-2026-12-12/).

| Tier | Run | Requests | RPS | p50 ms | p95 ms | p99 ms | Errors | API pod restarts |
|---|---|---|---|---|---|---|---|---|
| 25K | before 1 | 7,861 | 79.0 | 366 | 3,878 | 6,063 | 0.05% | 0 |
| 25K | after 1 | 7,328 | 73.3 | 1,027 | 3,327 | 4,431 | 0.03% | 0 |
| 25K | before 2 | 7,306 | 73.7 | 542 | 4,316 | 6,093 | 3.27% | 0 |
| 25K | after 2 | 8,065 | 80.9 | 218 | 2,865 | 3,448 | 0.02% | 0 |
| 50K | before 1 | 6,822 | 64.5 | 16 | 30,004 | 60,005 | 77.38% | 3 |
| 50K | after 1 | 7,496 | 72.3 | 3,045 | 8,995 | 11,068 | 0.31% | 0 |
| 50K | before 2 | 5,966 | 56.5 | 6 | 33,253 | 57,758 | 60.98% | 2 |
| 50K | after 2 | 8,514 | 84.6 | 2,067 | 8,153 | 9,014 | 0.14% | 0 |

- 50K no longer collapses, but it does **not** pass: p95 is 8 to 9 s against a 2 s limit. 25K does not pass either (p95 2.9 to 3.3 s).
- The low p50 of the "before" 50K runs is the instant 503 from ingress when no pod was ready.
- Refusals by the new limit count as errors. In "after 1" the API logs held 20 lines with status 503; in "after 2", none.
- Throughput stays near 80 requests per second in every healthy run. What sets that ceiling has not been isolated: the API pods, PgBouncer (clients waited for a server connection in all runs) and the load generator share 8 CPUs.

## Trace sampling: 50K before and after

The API traced every request. Keeping 10% of traces (`OTEL_TRACES_SAMPLER_ARG=0.1`) was the only difference between "full" and "sampled". Same image (main after the security fixes), limits, HPA and script; order full, sampled, full, sampled, so the database was larger for each "sampled" run than for the "full" run before it. Raw output: [`results/sampling-2026-12-12/`](results/sampling-2026-12-12/).

| 50K run | Requests | RPS | p50 ms | p95 ms | p99 ms | Errors |
|---|---|---|---|---|---|---|
| full 1 | 7,557 | 76.3 | 3,537 | 7,921 | 8,892 | 0.08% |
| sampled 1 | 8,527 | 84.5 | 2,467 | 6,765 | 7,884 | 0.02% |
| full 2 | 7,919 | 79.7 | 3,217 | 7,069 | 8,356 | 0.00% |
| sampled 2 | 8,701 | 87.7 | 3,018 | 5,732 | 6,397 | 0.05% |

Both sampled runs beat both full runs: about 10% more requests per second and about 15% lower p95. 50K still fails the 2 s limit. The sampled setting is now in the base configuration. The cost: an error trace is kept only one time in ten, so incident diagnosis relies on logs and metrics, which are complete. The seven-tier table above was measured with full tracing and was not rerun.

## What a larger deployment would need (estimate, not measured)

The healthy runs give about 29 requests per second per API CPU core (87.7 on 3 cores). The script generates about 0.7 requests per second per virtual user when the system is not the limit (58 with 83 users at 10K). Assuming CPU stays the limit and scales linearly, and running cores at 70%:

| Target users | Demand, requests/s | API cores needed |
|---|---|---|
| 50,000 | about 290 | about 14 |
| 100,000 | about 580 | about 29 |

That is beyond one laptop. It also assumes the database keeps up, which has not been tested at that rate.

## Not measured

- Any tier on a public or managed cluster, or with load from a separate machine.
- Browser metrics with more than 2 browser users, or with enough page journeys per tier for a stable percentile.
- Long soak runs. Each hold is 60 s.
