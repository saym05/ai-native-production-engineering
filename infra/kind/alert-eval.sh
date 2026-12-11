#!/usr/bin/env bash
# Evaluates the expressions behind infra/observability/alerts.yaml against the live in-cluster
# Prometheus (grafana/otel-lgtm), without the alert thresholds, to show the queries return data.
# The rules themselves are validated with promtool; they are not loaded into otel-lgtm's Prometheus.
set -uo pipefail
export MSYS_NO_PATHCONV=1
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && (pwd -W 2>/dev/null || pwd))"
OUT="${ROOT}/docs/infra/evidence/alert-expressions-live.txt"
kubectl --context kind-turaq -n observability port-forward svc/lgtm 19090:9090 >/dev/null 2>&1 &
PF=$!
trap 'kill ${PF} 2>/dev/null' EXIT
until curl -s localhost:19090/-/ready >/dev/null 2>&1; do sleep 1; done

q() {
  echo
  echo "## $1"
  echo "query: $2"
  curl -s -G localhost:19090/api/v1/query --data-urlencode "query=$2" \
    | python -c 'import sys,json; d=json.load(sys.stdin); print("status:", d["status"]); [print(" ", r["metric"], "=>", r["value"][1]) for r in d["data"]["result"]] or print("  (empty result)")'
}
M=http_server_duration_milliseconds
{
  echo "# live evaluation of alert expressions (thresholds removed) | $(date -u +%FT%TZ)"
  q "TuraqApiHigh5xxRatio (fires when > 0.05 for 2m)" \
    "(sum by (deployment_environment) (rate(${M}_count{job=\"turaq-api\", http_status_code=~\"5..\"}[2m])) or sum by (deployment_environment) (rate(${M}_count{job=\"turaq-api\"}[2m])) * 0) / sum by (deployment_environment) (rate(${M}_count{job=\"turaq-api\"}[2m]))"
  q "TuraqApiHighP95Latency (fires when > 500 ms for 5m)" \
    "histogram_quantile(0.95, sum by (le, deployment_environment) (rate(${M}_bucket{job=\"turaq-api\"}[5m])))"
  q "TuraqApiDownProd (fires when the result is non-empty for 1m)"     "absent_over_time(${M}_count{job=\"turaq-api\", deployment_environment=\"prod\"}[2m])"
  q "TuraqApiDownDev (fires when the result is non-empty for 1m)"     "absent_over_time(${M}_count{job=\"turaq-api\", deployment_environment=\"dev\"}[2m])"
  q "TuraqApiDown, negative control: an environment with no API (staging does not exist)"     "absent_over_time(${M}_count{job=\"turaq-api\", deployment_environment=\"staging\"}[2m])"
} > "${OUT}" 2>&1
cat "${OUT}"
