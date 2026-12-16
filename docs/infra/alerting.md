# Logs, alerts and the on-call helper

Issue #25. Local kind cluster only.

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
`OperationalError`). **No language model has been run.** If `ANTHROPIC_API_KEY` is set, one request
adds a short model assessment to the packet and phone message before delivery; it gets no tools.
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

The recorded drill used a mock. Real delivery is unverified. For an approved dev drill create a dedicated bot via BotFather, start its private chat and verify the destination ID. Use different credentials for the development bot. Supply the token and chat ID from the vault as mode 0600 files in a private tmpfs directory, without trailing newlines. Never use shell tracing. For an authorized assessment include a scoped Anthropic credential and an available model ID. Confirm the provider permits the sanitized diagnostic data. The responder sends only the deterministic findings and an explicit status if model access fails.

On a fresh, authorized kind installation, use these commands. The URL override prevents the mock endpoint from receiving real credentials. The VPS uses the same Secret name with the public API as its default. Reconcile existing Secrets via the vault before restarting.

```bash
kubectl --context kind-turaq -n observability create secret generic oncall-telegram \
  --from-literal=TELEGRAM_API_URL=https://api.telegram.org \
  --from-file=TELEGRAM_TOKEN=/run/turaq/obs/bot \
  --from-file=TELEGRAM_CHAT_ID=/run/turaq/obs/chat \
  --from-file=ANTHROPIC_API_KEY=/run/turaq/obs/model-key \
  --from-file=ONCALL_MODEL=/run/turaq/obs/model-id
kubectl --context kind-turaq -n observability rollout restart deploy/oncall
kubectl --context kind-turaq -n observability rollout status deploy/oncall
```

Trigger one approved synthetic dev alert through Alertmanager. Verify the phone receives the service, suspected cause, route, trace references, revision, runbook and assessment. Record UTC firing and arrival times and a redacted screenshot only after receipt. Three send attempts are allowed for network errors, 429 and 5xx. Permanent failures stop immediately. Timeouts can result in duplicate delivery. A Telegram API acknowledgement alone cannot prove phone receipt.
