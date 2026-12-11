# Load-testing method

Issue #24. Suite: `load-testing/k6/` (protocol VUs in `protocol.js`, real headless Chromium users in `browser.js`, shared tier math in `config.js`). `GET /healthz` is never part of the load.

## From target users to load (Little's Law)

L = λ × W, where L is concurrent users, λ is the arrival rate and W is the average session length.

Assumptions (parameters, all overridable by env): 10% of target users start a session in the peak hour (`PEAK_HOUR_SHARE=0.1`), a session lasts 300 s (`SESSION_SEC=300`), think time averages 3 s, and an iteration makes about 2.8 API calls across the persona mix. These are planning assumptions, not measured user behaviour; they are replaced by funnel analytics once real users exist.

| Tier | Target users | λ (sessions/s) | L = concurrent VUs | Planned RPS ≈ L × 2.8 / 3.1 |
|---|---|---|---|---|
| 1K | 1,000 | 0.03 | 8 | 7 |
| 5K | 5,000 | 0.14 | 42 | 38 |
| 10K | 10,000 | 0.28 | 83 | 75 |
| 25K | 25,000 | 0.69 | 208 | 188 |
| 50K | 50,000 | 1.39 | 417 | 377 |
| 75K | 75,000 | 2.08 | 625 | 565 |
| 100K | 100,000 | 2.78 | 833 | 752 |

All numbers in this table are Calculated, not Measured.

## Personas (weights are env parameters)

| Persona | Weight | Actions |
|---|---|---|
| Browser / reader | 60% | budget search sorted by monthly total, open a listing, list its slots |
| Active creator / mutator | 25% | lister adds a viewing slot, renter books it (exercises the no-double-booking lock; 409s are counted, not errors) |
| Search power user | 10% | distance search with radius, rooms and pagination; district + complete-only filter |
| Async-heavy | 5% | subscribe to a price alert; lister lowers the price, which writes outbox rows delivered off the request path |

Real accounts and JWTs are created in `setup()`; payloads are randomised. External APIs are disabled in the load environment (`TURAQ_EXTERNAL_APIS_ENABLED=false`) so Nominatim, Overpass and Telegram are never hit by load traffic.

## Running a tier

```bash
BASE_URL=http://localhost HOST_HEADER=api.turaq.local WEB_URL=http://app.turaq.local BROWSER_VUS=2   load-testing/run-tier.sh 1K        # full calculated VUs
load-testing/run-tier.sh 25K 0.1     # 10% scaled share when one laptop cannot generate the full tier
```

A scaled run is reported as scaled, with the factor, and is never presented as the full tier.
