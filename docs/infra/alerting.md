# Logs, alerts and the on-call helper

Issue #25. The monitoring stack below runs on local kind.
A separate [Docker Compose recovery drill](evidence/api-restart.md) tests API restart and local detection.

```
API ── OTLP (traces, metrics, logs) ──> otel-lgtm (Tempo, Prometheus, Loki)
                                              │ Prometheus rules
                                              v
                                        Alertmanager ──webhook──> on-call helper ──> phone (mock)
                                                                   │ read-only: Prometheus, Loki,
                                                                   │ Tempo, Kubernetes get/list
```

## Logs

The API writes JSON to stdout and also sends each record over OTLP to Loki. Exception messages and
stack traces are removed before export; only the exception type is sent (tested in
`scripts/ops/telemetry_tests`). Loki keeps `trace_id` as structured metadata:

```logql
{service_name="turaq-api", deployment_environment="dev"} | trace_id="<32 hex characters>"
```

Uvicorn's own start-up and error lines are not exported. Ingress logs stay on stdout.

## Alerts

Rules: `infra/observability/alerts.yaml`, mounted into Prometheus.

| Alert | Fires when | Severity |
|---|---|---|
| `TuraqApiHigh5xxRatio` | 5xx above 5% for 2 min | page |
| `TuraqApiHighP95Latency` | p95 above 500 ms for 5 min | page |
| `TuraqApiDownProd` | no prod API metrics for 1 min, then 30 s | page |
| `TuraqApiDownDev` | the same for dev | ticket |

Known gaps:

- The 5xx and latency rules are slower than the brief's two-minute target by design.
- They only see requests that reach the API. If every pod is unready, ingress answers 503 and no
  API metric records it; `ApiDown` covers missing pods, not failing readiness.
- Nothing alerts on restarts or `OOMKilled` (needs kube-state-metrics).
- Prometheus, Alertmanager and Loki keep data in `emptyDir`; a restart of the pod loses it.

## On-call helper

`scripts/ops/oncall/responder.py`, standard library only. For each firing alert it collects request
rate, 5xx rate, p95, deployment and pod state, the last rollouts, error logs and error traces, and
the commit and changed files that the deployer recorded on the running pods. It picks the runbook
for the alert and sends a short message: severity, suspected cause, affected endpoint, deployed
commit, runbook and a proposed command that **a human** runs. A rollout done with plain `kubectl`
records no commit, and the packet says so.

It cannot change anything:

- it sends only GET requests for evidence, to fixed base URLs;
- Kubernetes paths are restricted to pods, events, deployments and replicasets in the two app
  namespaces, and its ServiceAccount can only `get` and `list` them;
- the file contains no subprocess or shell call;
- both properties have tests (`python -m unittest discover -s scripts/ops/oncall`).

The suspected cause comes from fixed rules (scaled to zero, no ready pod, `OOMKilled`,
`OperationalError`). The cluster drill used rules alone. If `ANTHROPIC_API_KEY` is set, one request
adds a short model assessment to the packet after the phone message has gone out; it gets no tools.
That path is tested with a fake transport only.

The `otel-incident-triage` skill remains the interactive version for a developer's machine.

```bash
kubectl --context kind-turaq -n observability logs deploy/oncall        # full evidence packets
kubectl --context kind-turaq -n observability logs deploy/mock-telegram # what the phone would get
```

## Verified on 2026-12-12

| Check | Result | Evidence |
|---|---|---|
| Four rules loaded and healthy, Alertmanager connected | yes | [logs-trace-correlation.txt](evidence/logs-trace-correlation.txt) |
| One request found by `trace_id` in stdout, Loki and Tempo | yes | same file |
| `TuraqApiDownDev` fired on purpose (dev API scaled to 0) | mock phone message 110 s after the scale-down | [alert-drill.txt](evidence/alert-drill.txt) |
| Real API errors reach Loki with only the exception type, and the helper names the database | synthetic alert posted by hand after stopping PostgreSQL | [oncall-error-packet.txt](evidence/oncall-error-packet.txt) |
| Message names the endpoint and the deployed commit (2026-12-13) | synthetic alert after stopping PostgreSQL | [oncall-change-packet.txt](evidence/oncall-change-packet.txt) |
| ServiceAccount cannot delete, patch, create or read Secrets | yes | [oncall-rbac.txt](evidence/oncall-rbac.txt) |

The other three rules have not been fired. One timing run only.

```bash
scripts/ops/alert-drill.sh        # scales turaq-dev api to 0 and back
```

## Phone

The cluster drill used a mock destination. A separate [Telegram delivery check](evidence/telegram-delivery.md)
confirmed that the on-call sender can reach a private chat. The cluster still uses the mock destination.

To use Telegram, create the Secret below (values from your shell,
never from a file in the repository) and restart the helper. This has not been tried.

```bash
kubectl --context kind-turaq -n observability create secret generic oncall-telegram \
  --from-literal=TELEGRAM_API_URL=https://api.telegram.org \
  --from-literal=TELEGRAM_TOKEN="$TOKEN" --from-literal=TELEGRAM_CHAT_ID="$CHAT_ID"
kubectl --context kind-turaq -n observability rollout restart deploy/oncall
```

## Local on-call review for #25

The [recorded assessment](evidence/api-restart-codex.md) used external probe outcomes
and the Docker restart counter. The original application logs contained only successful requests.
The local harness provides measurements directly. Incoming webhook JSON cannot enable this path.

Run the following command from the repository root for a deterministic offline review.

```sh
python scripts/ops/assess_drill.py docs/infra/evidence/api-restart-fixed.txt
```

Only append `--codex` to request a subscription-backed assessment. The command requires
ChatGPT login, uses an empty temporary directory and sends a fixed route, failure counts,
restart delta and recovery times. The result is text for a human. The Kubernetes webhook
does not run this CLI. Its existing optional model integration is separate.
