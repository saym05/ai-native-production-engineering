# Turaq infrastructure (local, verified)

Issues: #18 containers, #19 Kubernetes, #20 OpenTelemetry. Requirements: brief sections 3.3 to 3.6.

Everything here runs on one laptop: Docker Desktop, docker compose, and a kind cluster named
`turaq`. There is no paid cloud, no purchased domain and no cloud account. Items that need those
are in [Not done yet](#not-done-yet); they wait on the owner's budget approval.

## Layout

| Path | What |
|---|---|
| `backend/Dockerfile`, `backend/.dockerignore` | API image: multi-stage (uv build stage, `python:3.12-slim` pinned by digest), runs as uid 10001, `migrate` target runs `alembic upgrade head` |
| `frontend/Dockerfile`, `frontend/nginx.conf` | Web image: Vite build on `nginxinc/nginx-unprivileged` (uid 101, port 8080, SPA fallback, `/healthz`) |
| `docker-compose.yml` | postgres, migrate, api, web (profile `web`), `grafana/otel-lgtm` |
| `.github/workflows/containers.yml` | Build, smoke test, Trivy SARIF upload, fail on fixable CRITICAL |
| `infra/k8s/base` | api Deployment/Service/HPA/PDB, migrate Job, web Deployment/Service/HPA/PDB, Ingresses |
| `infra/k8s/components/local-postgres` | **Local only** PostgreSQL StatefulSet + PVC |
| `infra/k8s/components/pgbouncer`, `infra/pgbouncer/` | PgBouncer (transaction pooling, 2 replicas) between the API and PostgreSQL |
| `infra/k8s/components/backup` | daily `pg_dump` CronJob and its PVC |
| `infra/terraform/` | cloud target and kind add-ons as Terraform, never applied ([iac.md](iac.md)) |
| `infra/k8s/overlays/{dev,prod}` | Namespaces `turaq-dev` / `turaq-prod`, hosts, env config |
| `infra/k8s/observability` | **Local only** `grafana/otel-lgtm` (OTel Collector, Prometheus, Tempo, Loki, Grafana) in namespace `observability` |
| `infra/kind/` | `cluster.yaml`, ingress-nginx values, `up.sh`, evidence and chaos scripts |
| `infra/observability/` | Grafana RED dashboard JSON, Prometheus alert rules |
| `docs/infra/evidence/` | Raw output captured from the commands below |

## Run it

### docker compose

```bash
cp .env.example .env              # optional; local placeholders are built in
docker compose up -d --build      # postgres -> migrate -> api and worker, plus otel-lgtm
curl localhost:8000/api/v1/listings
# Grafana: http://localhost:3000 (admin/admin, local only)
docker compose --profile web up -d --build   # adds web once frontend/package.json exists
```

Postgres is not published on the host (host port 55432 belongs to the separate dev container).

### kind

Needs Docker, kind, kubectl, helm and openssl.

```bash
infra/kind/up.sh
```

`up.sh` creates the `turaq` cluster (host ports 80/443), installs metrics-server
(`--kubelet-insecure-tls`) and ingress-nginx (values in `infra/kind/ingress-nginx-values.yaml`),
deploys `grafana/otel-lgtm`, builds and loads `turaq-api:local` and `turaq-web:local`, generates a
self-signed `*.turaq.local` certificate and the app secrets **at runtime**, applies both overlays
and waits for postgres, the migration Job and the rollouts.

Secrets are never committed. `up.sh` runs the equivalent of:

```bash
pg_pw=$(openssl rand -hex 24)
kubectl -n turaq-prod create secret generic turaq-secrets \
  --from-literal=postgres-password="$pg_pw" \
  --from-literal=database-url="postgresql+psycopg://turaq:${pg_pw}@postgres:5432/turaq" \
  --from-literal=jwt-secret="$(openssl rand -hex 24)" \
  --from-literal=telegram-webhook-secret="$(openssl rand -hex 24)"
kubectl -n turaq-prod create secret tls turaq-tls --cert tls.crt --key tls.key
```

Reach the hosts with `curl -k --resolve <host>:443:127.0.0.1 https://<host>/...`, or add
`127.0.0.1 dev.turaq.local app.turaq.local api.turaq.local` to the hosts file. Grafana (local only,
admin/admin): `kubectl --context kind-turaq -n observability port-forward svc/lgtm 13000:3000`.
It is not behind the ingress because the edge CSP header, set globally on ingress-nginx, blocks
Grafana's inline scripts.

| Host | Namespace | Routes |
|---|---|---|
| `dev.turaq.local` | turaq-dev | `/` web, `/api` api |
| `app.turaq.local` | turaq-prod | `/` web, `/api` api |
| `api.turaq.local` | turaq-prod | `/` api |

Helper scripts:

```bash
infra/kind/seed-demo-data.sh app.turaq.local 30   # demo listings through the public API
infra/kind/capture-evidence.sh   # kubectl state, describe hpa, curl through the ingress
infra/kind/trace-evidence.sh     # trace_id from API logs -> ingress log -> Tempo
infra/kind/alert-eval.sh         # alert expressions evaluated on the live Prometheus
infra/kind/chaos-pod-kill.sh     # deletes one prod api pod under traffic and times recovery
```

## Data layer, secrets and cost

| Topic | Document |
|---|---|
| Connection pooling: 50K tier before and after | [../load-testing/REPORT.md](../load-testing/REPORT.md#pgbouncer-50k-before-and-after-48) |
| Backups and the executed restore drill | [backup-restore-drill.md](backup-restore-drill.md) |
| Chaos drill: database pod loss | [chaos-drill.md](chaos-drill.md) |
| Secrets and rotation | [secrets.md](secrets.md) |
| TLS | [tls.md](tls.md) |
| Infrastructure as Code | [iac.md](iac.md) |
| Cost estimate | [finops.md](finops.md) |

No public deployment exists.

## What is verified

Everything below was run on 2026-12-11 on a Windows 11 laptop (Docker Desktop 29.8.1, kind
v0.33.0, node image kindest/node v1.37.0, ingress-nginx chart 4.15.1 / controller 1.15.1,
metrics-server chart 3.14.0, grafana/otel-lgtm 0.43.0). The files are raw command output.

### Containers (#18)

| Check | Result | Evidence |
|---|---|---|
| API image runs as uid 10001; in the pod the root filesystem is read-only | `uid=10001(turaq)` in Docker and in the pod; `touch /app/x` -> Read-only file system | [image-user.txt](evidence/image-user.txt) |
| Trivy, HIGH+CRITICAL, `--ignore-unfixed`, before fix | 1 CRITICAL (PyJWT CVE-2026-102268), 7 HIGH; gate exit 1 | [trivy-api-before.txt](evidence/trivy-api-before.txt) |
| PyJWT 2.10.1 -> 2.14.0, 32 backend tests pass, rescan | 0 CRITICAL, 2 HIGH (starlette, needs a FastAPI upgrade); gate exit 0 | [trivy-api.txt](evidence/trivy-api.txt) |
| `docker compose up` | postgres healthy, migrate exited 0, api healthy, otel-lgtm healthy | [compose-ps.txt](evidence/compose-ps.txt) |
| `frontend/nginx.conf` | `nginx -t` passes on nginx-unprivileged 1.29 | run locally, not saved |

The web image (`frontend/Dockerfile`) was **not** built: `frontend/` source is on another branch.
In kind, `up.sh` builds a placeholder `turaq-web:local` from the real `frontend/nginx.conf` plus a
stub `index.html`, so the web Deployment, probes and routing are exercised. CI skips the web job
until `frontend/package.json` exists. The workflow itself has not run on GitHub yet (it runs on
this PR).

### Kubernetes (#19)

| Check | Result | Evidence |
|---|---|---|
| Both overlays applied, all pods Ready, migration Job Complete | turaq-dev and turaq-prod: api 2/2, web 2/2, postgres 1/1, PVC Bound | [k8s-turaq-dev.txt](evidence/k8s-turaq-dev.txt), [k8s-turaq-prod.txt](evidence/k8s-turaq-prod.txt) |
| Cluster add-ons | ingress-nginx, metrics-server, lgtm Running | [k8s-cluster-overview.txt](evidence/k8s-cluster-overview.txt) |
| HPA reads real CPU and scales | prod api `SuccessfulRescale` events: 2 -> 4 (CPU above target under test traffic), -> 3, -> 2 (below target), then -> 3 again while new pods were starting at the old 500m CPU limit; back to 2 replicas at capture time | [k8s-hpa-describe.txt](evidence/k8s-hpa-describe.txt) |
| `up.sh` is re-runnable | second run exit 0, kept existing secrets, re-ran the migration Job | [kind-up-rerun.txt](evidence/kind-up-rerun.txt) |
| Host routing | `api.turaq.local` and `app.turaq.local` -> turaq-prod, `dev.turaq.local` -> turaq-dev, `/` on app host -> web | [ingress-curl.txt](evidence/ingress-curl.txt) |
| Security headers at the edge | HSTS (`max-age=31536000; includeSubDomains`), X-Content-Type-Options, X-Frame-Options, CSP, Referrer-Policy, Permissions-Policy | [ingress-curl.txt](evidence/ingress-curl.txt) |
| HTTP -> HTTPS | 308 to `https://` | [ingress-curl.txt](evidence/ingress-curl.txt) |
| Body size cap | 64 KiB POST to `/api/v1/auth/login` -> 413 (cap 16k) | [ingress-curl.txt](evidence/ingress-curl.txt) |
| Per-route rate limit | 30 quick logins -> mix of 401 and 429 (2 rps, burst x3) | [ingress-curl.txt](evidence/ingress-curl.txt) |
| General rate limit | 300 parallel listing requests in about 1 s -> 200 and 429 (20 rps, burst x3) | [ingress-curl.txt](evidence/ingress-curl.txt) |
| Compression | `content-encoding: gzip` on listings JSON | [ingress-curl.txt](evidence/ingress-curl.txt) |
| Self-healing, pod kill under traffic | replacement pod created after 0.98 s, Ready after 15.4 s; 70/70 requests returned 200 | [chaos-pod-kill.txt](evidence/chaos-pod-kill.txt) |
| Same drill, earlier, during an HPA scale-up and with a 500m CPU limit | Ready after 36.1 s; 54/54 requests 200. This is why the CPU limit went to 1 core | [chaos-pod-kill-during-hpa-scaleup.txt](evidence/chaos-pod-kill-during-hpa-scaleup.txt) |

Notes, so nobody over-reads the table:

- The gzip header on API JSON comes from the API's own `GZipMiddleware`; ingress-nginx has
  `use-gzip` on as well but passes already-compressed bodies through. The web placeholder page
  is below the 1 KiB gzip threshold, so ingress gzip on a static asset is not shown yet.
- On kind all clients share one source IP (the Docker gateway), so "per-IP" limits behave like a
  global limit in these tests.
- kind and Docker Desktop needed two workarounds, both in `up.sh`: images are loaded with
  `docker save --platform linux/amd64 | ctr import` because `kind load docker-image` fails with
  the containerd image store, and the local-path provisioner's helper image is switched to
  busybox because the preloaded helper fails to unpack ("invalid tar header").
- The first `up.sh` run was interrupted twice by script bugs (Windows paths, the placeholder
  build running as non-root) that are fixed; the run that brought the cluster up was then
  edited while running, so its tail was garbled. The clean re-run above is the reference.

### OpenTelemetry (#20)

| Check | Result | Evidence |
|---|---|---|
| Metric names in Prometheus | `http_server_duration_milliseconds_{bucket,count,sum}`, `http_server_active_requests`, `db_client_connections_usage` (instrumentation 0.59b0, old HTTP semconv) | [prometheus-metric-names.txt](evidence/prometheus-metric-names.txt) |
| One trace from the edge to the database | `trace_id` from the API JSON log found in the ingress-nginx access log and in Tempo: ingress-nginx server span (root) -> FastAPI `GET /api/v1/listings` -> `connect` + 2 SQL spans | [otel-trace.txt](evidence/otel-trace.txt) |
| RED dashboard renders with live data | rate, 4xx/5xx ratio, p50/p95/p99, p95 by route, DB pool, in-flight | [grafana-turaq-red.png](evidence/grafana-turaq-red.png), JSON in `infra/observability/dashboards/turaq-red.json` |
| Alert rules are valid | `promtool check rules`: 4 rules, SUCCESS | [promtool-check-rules.txt](evidence/promtool-check-rules.txt) |
| Alert expressions return data | 5xx ratio 0 (dev, prod), p95 about 21-24 ms, api-down empty for prod and dev (healthy) and 1 for a non-existent environment (negative control) | [alert-expressions-live.txt](evidence/alert-expressions-live.txt) |

Small fix found along the way: the OTel resource had no `service.instance.id`, so the two uvicorn
workers pushed identical series. `backend/app/telemetry.py` now adds `hostname-pid`.

Gaps in #20 that remain:

- Alert rules, Loki log shipping and the on-call helper were added afterwards under #25:
  [alerting.md](alerting.md). The phone is a mock. The two `ApiDown` expressions changed then, so
  `alert-expressions-live.txt` shows the earlier form of them.
- The ingress-nginx span has no name in Tempo (shown as `(unnamed)`); the trace id still links it.
- External API spans (Nominatim, Overpass, Telegram) are instrumented in code but the cluster runs
  with `TURAQ_EXTERNAL_APIS_ENABLED=false`, so no such span appears in the captured trace.
- No USE dashboard for nodes yet (kind has no node exporter installed).

## Not done yet

These need a paid service, a domain or a cloud account, so they wait on the owner's budget
approval:

- **`.kz` domain and DNS.** Hosts are `*.turaq.local` via `--resolve` / hosts file.
- **Public TLS with an A+ rating.** Certificates are self-signed and generated by `up.sh` at
  runtime; no cert-manager / Let's Encrypt, no SSL Labs scan.
- **Managed Kubernetes and registry** (EKS/ECR or an approved equivalent). Images are loaded into
  kind directly; nothing is pushed to a registry.
- **Applying the Terraform**, remote state and `plan` previews. The code exists and is validated only.
- **WAF / DDoS protection and billing alerts.**
- **Managed PostgreSQL** and off-machine backups. PgBouncer, the backup CronJob and the restore
  drill run on kind only.
- **Secrets manager** (External Secrets / Sealed Secrets / Vault) and GitHub Actions OIDC in use.
  Secrets are created by `up.sh` from random values and never committed.
- **GitOps / automated rollback** (Argo CD or Flux).
- **Gateway API migration.** The upstream `kubernetes/ingress-nginx` repository is archived
  (retired in March 2026); the controller works today but will get no fixes. Moving to a Gateway
  API implementation is the follow-up.
