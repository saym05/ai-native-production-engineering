# Unit economics (requirement 1.5)

**Status on 2026-12-13: a model, not a measurement.** Turaq has no customers, no revenue and no
cloud bill. Cloud prices and the exchange rate are published figures. The cluster size at each tier,
the price, the share of paying listers and the acquisition cost are assumptions.

Reproduce every number: `python docs/product/unit_economics.py`.

## What each input is

| Input | Value | Kind | Source |
|---|---|---|---|
| Kubernetes master, per hour | 14.6189 ₸ per vCPU, 3.8203 ₸ per GB RAM | published price | [Yandex Cloud Kazakhstan, Managed Kubernetes pricing](https://yandex.cloud/ru-kz/docs/managed-kubernetes/pricing), read 2026-12-13, VAT included |
| Worker node, 2 vCPU 2 GB | 12,528 ₸ + 3,355.71 ₸ per month; 64 GB HDD 1,551.09 ₸ | published calculator example, scaled per vCPU and GB | same page |
| KZT per USD | 469.33 | published rate, 2026-12-12 | [National Bank of Kazakhstan](https://nationalbank.kz/rss/get_rates.cfm?fdate=12.12.2026) |
| Geocoding (Nominatim, Overpass) | 0 up to 10K users, self-hosted at 100K | public instances forbid heavy use | [Nominatim usage policy](https://operations.osmfoundation.org/policies/nominatim/) |
| Telegram Bot API, Google sign-in | 0 | free at this volume | [Telegram bots FAQ](https://core.telegram.org/bots/faq) |
| LLM tokens per active user | 0 | design | the product calls no model at run time |
| Cluster shape per tier | see the script | **assumption** | not load tested on these machines |
| Price per paying lister | 3,000 ₸ per month | **assumption** | reference only: Krisha.kz "Plus" 3,350 ₸ in the App Store ([competitors.md](competitors.md)) |
| Share of active users who pay | 5% | **assumption** | none |
| Acquisition cost per active user | 600 ₸ | **assumption** | none; no campaign has run |

PostgreSQL is priced as an ordinary VM of the same size, not as a managed database, so the real
bill would be higher. Traffic, the load balancer, the container registry, the domain and staff time
are not included.

## Monthly cost, ₸

| Line | 1K users | 10K users | 100K users |
|---|---|---|---|
| Kubernetes master | 43,056 | 43,056 | 129,168 |
| Worker nodes | 55,004 | 82,506 | 427,622 |
| PostgreSQL (priced as one VM) | 27,502 | 27,502 | 105,354 |
| Self-hosted geocoding | 0 | 0 | 106,906 |
| Telegram, Google sign-in | 0 | 0 | 0 |
| LLM tokens per user | 0 | 0 | 0 |
| **Total** | **125,562** | **153,064** | **769,050** |
| Total in USD | 268 | 326 | 1,639 |
| **Cost per active user** | **125.6** | **15.3** | **7.7** |

## Margin and payback under the assumptions

ARPU = price x share paying = 150 ₸. Gross margin = (ARPU - cost per user) / ARPU.
CAC payback = CAC / (ARPU x gross margin).

| | 1K users | 10K users | 100K users |
|---|---|---|---|
| Gross margin | 16% | 90% | 95% |
| CAC payback, months | 24.6 | 4.5 | 4.2 |

## Sensitivity: one input changed at a time

| Change | Margin 1K / 10K / 100K | Payback months 1K / 10K / 100K |
|---|---|---|
| base case | 16% / 90% / 95% | 24.6 / 4.5 / 4.2 |
| price 2,000 ₸ | -26% / 85% / 92% | never / 7.1 / 6.5 |
| price 5,000 ₸ | 50% / 94% / 97% | 4.8 / 2.6 / 2.5 |
| 1% pay | -319% / 49% / 74% | never / 40.8 / 26.9 |
| 10% pay | 58% / 95% / 97% | 3.4 / 2.1 / 2.1 |
| CAC 2,000 ₸ | 16% / 90% / 95% | 81.8 / 14.8 / 14.1 |

What this says: at 1K users the fixed cluster cost decides the result, and a price below about
2,500 ₸ loses money. From 10K users the share of listers who pay matters more than infrastructure.
Both unknowns need the pricing test in [validation/fake-door.md](validation/fake-door.md) and the
letters of intent before this table can support a decision.

## AI cost of building, kept apart from cost per user

The orchestrator caps one run at 3 USD by default ([ORCHESTRATOR.md](../agents/ORCHESTRATOR.md)).
Codex reported token usage in [the phone workflow](../agents/ORCHESTRATOR.md). Subscription billing supplied no per-feature dollar cost.

## Revenue options (hypotheses)

Listers pay per month or per listing; agencies pay per seat; renters pay for a concierge check.
None has a tested price.

## Growth loop

A share button on each listing and a first-party funnel are built ([GROWTH.md](GROWTH.md)). The [pilot counts](pilot-2026-12-17.md) do not measure paid conversion.
