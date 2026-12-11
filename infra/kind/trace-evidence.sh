#!/usr/bin/env bash
# Sends traffic through the ingress, takes a trace_id from the API's JSON logs, and looks the
# same trace up in Tempo through Grafana's datasource proxy. Also checks the ingress access
# log carries the same trace_id. Writes docs/infra/evidence/otel-trace.txt.
set -uo pipefail
export MSYS_NO_PATHCONV=1
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && (pwd -W 2>/dev/null || pwd))"
OUT="${ROOT}/docs/infra/evidence/otel-trace.txt"
K="kubectl --context kind-turaq"
RES="--resolve api.turaq.local:443:127.0.0.1 --resolve dev.turaq.local:443:127.0.0.1"
G="http://localhost:13000"   # kubectl port-forward, started below
${K} -n observability port-forward svc/lgtm 13000:3000 >/dev/null 2>&1 &
PF=$!
trap 'kill ${PF} 2>/dev/null' EXIT
until curl -s "${G}/api/health" >/dev/null 2>&1; do sleep 1; done
TMPF="$(mktemp)"; command -v cygpath >/dev/null 2>&1 && TMPF="$(cygpath -m "${TMPF}")"
GA="-u admin:admin"   # grafana/otel-lgtm default local admin; local-only instance

{
  echo "# OTel trace correlation | $(date -u +%FT%TZ)"
  echo
  echo "## 1. traffic through ingress-nginx"
  for i in $(seq 1 60); do
    curl -sk ${RES} -o /dev/null https://api.turaq.local/api/v1/listings
    curl -sk ${RES} -o /dev/null "https://dev.turaq.local/api/v1/listings?city=Almaty"
  done
  for i in $(seq 1 5); do curl -sk ${RES} -o /dev/null https://api.turaq.local/api/v1/listings/999999; done
  marker_code=$(curl -sk ${RES} -o /dev/null -w '%{http_code}' 'https://api.turaq.local/api/v1/listings?limit=7')
  echo "sent 120 listing searches (prod + dev), 5 x 404, and one marker request ?limit=7 -> ${marker_code}"
  sleep 3

  echo
  echo "## 2. API JSON log line (turaq-prod) for a listings request"
  line=""
  for p in $(${K} -n turaq-prod get pods -l app.kubernetes.io/name=turaq-api -o jsonpath='{.items[*].metadata.name}'); do
    l=$(${K} -n turaq-prod logs "${p}" --tail=400 | grep '"msg": "request"' | grep '"route": "/api/v1/listings"' | grep -v '"trace_id": null' | tail -1)
    [ -n "${l}" ] && line="${l}" && pod="${p}"
  done
  echo "pod: ${pod:-none}"
  echo "${line}"
  tid=$(echo "${line}" | python -c 'import sys,json; print(json.loads(sys.stdin.read())["trace_id"])')
  echo "trace_id=${tid}"

  echo
  echo "## 3. ingress-nginx access log line with the same trace_id"
  ${K} -n ingress-nginx logs deploy/ingress-nginx-controller --tail=2000 | grep "${tid}" | tail -2 || echo "(not found in ingress log)"

  echo
  echo "## 4. Tempo lookup via Grafana datasource proxy: GET /api/datasources/proxy/uid/tempo/api/v2/traces/${tid}"
  sleep 10   # Tempo ingests traces in batches
  curl -s ${GA} "${G}/api/datasources/proxy/uid/tempo/api/v2/traces/${tid}" -o "${TMPF}" -w 'http_status=%{http_code}\n'
  python - "${TMPF}" <<'PY'
import json, sys
doc = json.load(open(sys.argv[1]))
trace = doc.get("trace", doc)
spans = []
for rs in trace.get("resourceSpans", trace.get("batches", [])):
    attrs = {a["key"]: list(a["value"].values())[0] for a in rs["resource"].get("attributes", [])}
    for ss in rs.get("scopeSpans", rs.get("instrumentationLibrarySpans", [])):
        for s in ss["spans"]:
            dur = (int(s["endTimeUnixNano"]) - int(s["startTimeUnixNano"])) / 1e6
            spans.append((int(s["startTimeUnixNano"]), attrs.get("service.name"), attrs.get("deployment.environment", ""), s.get("name", "(unnamed)") + " [" + s.get("kind", "").replace("SPAN_KIND_", "").lower() + "]", round(dur, 2), s.get("parentSpanId", "")))
spans.sort()
print(f"spans in trace: {len(spans)}")
print(f"{'service':<16} {'env':<6} {'duration_ms':>11}  span")
for _, svc, env, name, dur, parent in spans:
    print(f"{svc or '?':<16} {env:<6} {dur:>11}  {name}{'' if parent else '   (root)'}")
PY
} > "${OUT}" 2>&1
cat "${OUT}"
