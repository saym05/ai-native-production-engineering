# Turaq: infrastructure summary

Part 3 of the rubric, 30%. State on 2026-12-17. Not part of the 7 minute talk.

The app is public at https://turaq.com.kz (checked on 17 December: Let's Encrypt certificate, HTTP redirects to HTTPS). Every measurement and drill below was made on one Windows laptop in a kind cluster, not on the public server.

![Infrastructure diagram: built parts and parts that do not exist](assets/diagrams/infra.png)

## Running locally

| Area | What works | Limit |
|---|---|---|
| Ingress | ingress-nginx, HTTP to HTTPS redirect, HSTS, security headers, gzip, rate limits (20 per second general, 2 for auth), body size caps | Self-signed certificate for `*.turaq.local` |
| Containers | Multi-stage, non-root, digest-pinned images; Trivy blocks fixable critical CVEs | Images are loaded into kind, no registry |
| Kubernetes | Kustomize with dev and prod namespaces, probes, requests and limits, HPA (prod API 2 to 6, web 2 to 4), PodDisruptionBudgets | One node |
| Data | PostgreSQL 17 behind 2 PgBouncer pods, migration job, daily `pg_dump` | One database pod; backups on the same node |
| Telemetry | OpenTelemetry to Loki, Tempo, Prometheus and Grafana; one trace id from ingress to database query | No external-API span captured; logs carry no user id |
| Alerts | 4 Prometheus rules, Alertmanager, read-only on-call helper whose message names cause, endpoint and deployed commit | Mock phone, not Telegram; one rule fired on purpose |

## Dashboards under load

A later run on the final code with browser users at every tier is contaminated by the load generator (host CPU 97% at 1K); a 25K check without browsers gave p95 2.3 s and 1.6% errors. Both are in `docs/load-testing/REPORT.md`.

![Grafana panels over the seven final load runs: request rate, p95 latency, 5xx share, database pool](assets/screens/grafana-final-run.png)
*Grafana Explore with the dashboard queries, namespace turaq-dev, 2026-12-12 14:52 to 15:12 UTC. Rate, errors, duration and database pool. A USE dashboard for the node does not exist.*

## Drills

| Drill | Result |
|---|---|
| Kill an API pod | 70 of 70 requests answered; new pod ready after 15.4 s |
| Lose the database pod | 29 of 51 requests failed; after a fix 2 of 51 |
| Restore a backup | 20.2 s for backup, restore and comparison of 8 tables |
| API down alert | Message on the mock phone 110 s after the outage started |
| Deploy a broken release | Readiness failed, previous images restored; the healthy rollout took 64 s |

Postmortem: `docs/infra/postmortem-01.md`. Runbooks: `docs/infra/RUNBOOKS.md`.

## Not built, and why

| Requirement | State | What it needs |
|---|---|---|
| `api`, `dev` and `obs` hosts | Only `turaq.com.kz` itself has been checked | DNS records and verification |
| SSL Labs A or A+ with proof image | Certificate is live, no grade taken | Run the scan and save the result |
| EKS and ECR or an approved equivalent | Terraform written, validated, never planned or applied | Cloud account and budget |
| Managed database, Redis | Not done; an outbox worker delivers alerts without a broker | Budget |
| Secrets manager, GitHub OIDC | Role written in Terraform only | Cloud account |
| Zero-downtime CI/CD with automatic rollback | The orchestrator's deployer rolls back on the local cluster; CI does not deploy | A real environment |
| WAF and billing budget alerts | Budget alerts in Terraform only | Cloud account |

## Cost

The bill for the current server and domain is not recorded in the repository. A `.kz` name must point at servers in Kazakhstan, so the public plan is Yandex Cloud Kazakhstan: about 125,600 ₸ (268 USD) a month from published prices. The AWS Terraform (about 223 USD a month in eu-central-1) could not serve a `.kz` domain and has not been ported. Activation checklist: `docs/infra/finops.md`.
