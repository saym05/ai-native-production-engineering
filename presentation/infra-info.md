# Infrastructure: grading summary

Part 3 of the rubric (30%). Status on 2026-12-11: no infrastructure evidence committed. No cloud resources were created or changed while preparing these documents.

## Live endpoints

| Endpoint | URL | TLS (SSL Labs) | Status |
|---|---|---|---|
| Production app | | | Missing |
| Production API | | | Missing |
| DEV | | | Missing |
| Observability | | | Missing |

## Platform

| Component | Implementation | Proof | Status |
|---|---|---|---|
| .kz domain and DNS | | DNS records | Missing |
| TLS everywhere, HSTS, auto-renew | | docs/infra/tls-proof.png | Missing |
| Reverse proxy / ingress (routing, rate limits, headers, compression) | | config | Missing |
| Container registry + image scan (Trivy/Grype) | | CI log | Missing |
| Kubernetes (dev/prod split, probes, limits, HPA, PDB) | | manifests | Missing |
| IaC with remote state, plan on PR | | infra/ | Missing |
| CI/CD with rollout and auto-rollback | | workflow | Missing |
| PostgreSQL + pooling, daily backups | | docs/infra/backup-restore-drill.md | Missing |
| Redis / async queue | | | Missing |
| Secrets manager, GitHub OIDC | | | Missing |
| WAF / DDoS, billing alerts | | | Missing |

## Observability

| Proof | Status |
|---|---|
| End-to-end trace_id (ingress, API, DB, queue, external) | Missing |
| JSON logs with trace_id, no PII | Missing |
| RED and USE dashboards | Missing |
| SLO alerts to phone | Missing |
| AI on-call diagnosis attached to alert | Missing |

## Load tests (docs/load-testing/REPORT.md)

| Target users | 1K | 5K | 10K | 25K | 50K | 75K | 100K |
|---|---|---|---|---|---|---|---|
| Concurrent VUs (browser + protocol) | untested | untested | untested | untested | untested | untested | untested |
| Achieved RPS | untested | untested | untested | untested | untested | untested | untested |
| API p50 / p95 / p99 | untested | untested | untested | untested | untested | untested | untested |
| LCP / FCP under load | untested | untested | untested | untested | untested | untested | untested |
| Error rate | untested | untested | untested | untested | untested | untested | untested |
| DB CPU / connections | untested | untested | untested | untested | untested | untested | untested |
| Pod replicas | untested | untested | untested | untested | untested | untested | untested |
| Cost estimate | untested | untested | untested | untested | untested | untested | untested |

Little's Law: concurrent users L = arrival rate λ × average session time W. Bottleneck and tuning log: Missing.

## Resilience

| Item | Status |
|---|---|
| Chaos scenario 1 (self-healing, alert < 2 min, AI diagnosis) | Missing |
| Chaos scenario 2 | Missing |
| Postmortem (docs/infra/postmortem-01.md) | Missing |
| Runbooks for top 5 failure modes | Missing |
| FinOps: idle vs peak monthly cost (docs/infra/finops.md) | Missing |
