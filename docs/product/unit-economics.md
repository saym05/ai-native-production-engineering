# Unit Economics Model

- Issue: #9 (model structure)
- Requirement: 1.5 (cost per active user at 1K, 10K, 100K users vs target ARPU, gross margin, CAC payback)
- Status on 2026-12-11: **Structure only.** Inputs are either sourced (URL and access date) or marked TODO. There is no ARPU, CAC or conversion number here because we have no customers, prices or campaigns yet. Do not fill TODOs with guesses; fill them from measurements (load tests, cloud bills) or from sources.

## Definitions

- Active user (AU): a renter or lister who performed at least one search, listing edit or booking in the calendar month.
- Cost per AU = (infrastructure + external APIs + LLM) per month / AU per month.
- Gross margin = (revenue - cost of serving) / revenue.
- CAC payback (months) = CAC / (ARPU x gross margin).

## Inputs

| ID | Input | Value | Source / status |
|---|---|---|---|
| I1 | EKS control plane, standard support | 0.10 USD per cluster per hour | https://aws.amazon.com/eks/pricing/ (accessed 2026-12-11) |
| I2 | EKS control plane, extended support | 0.60 USD per cluster per hour | same as I1 |
| I3 | Worker nodes (EC2 instance type, count, region) | TODO | Choose region and type in infra Issue; price from https://aws.amazon.com/ec2/pricing/on-demand/ |
| I4 | PostgreSQL (RDS instance and storage) | TODO | https://aws.amazon.com/rds/postgresql/pricing/ |
| I5 | Load balancer | TODO | https://aws.amazon.com/elasticloadbalancing/pricing/ |
| I6 | Data transfer out | TODO | https://aws.amazon.com/ec2/pricing/on-demand/ (data transfer section) |
| I7 | Observability (ADOT collector, CloudWatch or managed Prometheus) | TODO | https://aws.amazon.com/cloudwatch/pricing/ |
| I8 | Container registry (ECR) storage | TODO | https://aws.amazon.com/ecr/pricing/ |
| I9 | Telegram Bot API messages | 0 by default; paid broadcasts above about 30 messages per second cost 0.1 Stars per message | https://core.telegram.org/bots/faq (accessed 2026-12-11). Stars to USD rate: TODO |
| I10 | Map tiles and geocoding provider | TODO | Provider not chosen (OpenStreetMap-based, 2GIS, or other); record its price page URL |
| I11 | LLM tokens | 0 in V1 (no LLM feature in V1 scope, see `ceo-review.md`, issue #8) | If an LLM feature is added: model price page URL and tokens per AU measured in staging |
| I12 | .kz domain and TLS | TODO | Registrar price page URL |
| I13 | Requests per AU per month | TODO | Measure from analytics and load-test profiles (requirement 2.6) |
| I14 | ARPU | TODO, no value | Only after a pricing experiment (`validation/fake-door.md`) or LOIs state a price |
| I15 | CAC | TODO, no value | Only after a measured acquisition channel |
| I16 | KZT/USD rate | TODO | National Bank of Kazakhstan rate on the calculation date, with URL |

## Model per scale

Fixed costs (control plane, minimum DB) are spread over AUs; variable costs scale with requests. Fill each cell from the inputs; write the formula used next to the value.

| Line | 1K AU | 10K AU | 100K AU | Formula |
|---|---|---|---|---|
| EKS control plane (I1) | 0.10 x 730 h = 73 USD/month per cluster | same, per cluster | same, per cluster | I1 x hours per month (730) x clusters |
| Worker nodes | TODO | TODO | TODO | I3 x node count from load test at that scale |
| Database | TODO | TODO | TODO | I4 at the size the load test needed |
| Load balancer | TODO | TODO | TODO | I5 |
| Data transfer | TODO | TODO | TODO | I6 x GB from I13 |
| Observability | TODO | TODO | TODO | I7 |
| Registry | TODO | TODO | TODO | I8 |
| Telegram | TODO (expected 0 at this scale; verify peak sends per second) | TODO | TODO | I9 |
| Maps | TODO | TODO | TODO | I10 |
| LLM | 0 | 0 | 0 | I11 (V1) |
| **Total cost / month** | TODO | TODO | TODO | sum |
| **Cost per AU** | TODO | TODO | TODO | total / AU |
| ARPU | TODO | TODO | TODO | I14 |
| Gross margin | TODO | TODO | TODO | (ARPU - cost per AU) / ARPU |
| CAC payback | TODO | TODO | TODO | I15 / (ARPU x margin) |

Note on 730 hours: 365 x 24 / 12 = 730 hours per month, a convention, not a measured value.

## Revenue model candidates (hypotheses, not validated)

- Listers pay per listing or per month (tested with fake-door and LOIs).
- Agencies pay per seat or per listing bundle.
- Renters pay for a concierge check (tested in the concierge pilot).

None of these has a price yet. Krisha.kz sells promotion packages and a "Plus" subscription (App Store in-app purchases: 3,350 KZT and 4,200 KZT; see `competitors.md`, issue #8), so the incumbent already charges listers for visibility; how many listers buy it is unknown. That is a reference point, not our ARPU.

## Growth loop (requirement 1.5, to design)

Candidate: each listing has a public, shareable page with the full monthly cost breakdown, indexable by search engines (programmatic SEO by district and budget). Status: hypothesis; measure share-to-visit and visit-to-signup once live.
