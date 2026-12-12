#!/usr/bin/env bash
# Run load tiers against the kind cluster's turaq-dev namespace and sample pods, database
# connections and host CPU while each tier runs.
#
# Usage: scripts/ops/load-cluster.sh <label> <tier> [tier...]
# Output: $OUT_DIR/<label>/ (default: a temp directory). setup_data is stripped from the k6
# summaries because it holds login tokens.
#
# With BROWSER_VUS=n, n headless Chromium users run browser.js against dev.turaq.local at the same
# time as the protocol load, the same small cohort at every tier.
#
# The dev ingress rate limits are lifted for the run (every client shares one IP on kind) and
# restored by a trap, also when the run is interrupted.
set -uo pipefail
export MSYS_NO_PATHCONV=1
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && (pwd -W 2>/dev/null || pwd))"
label="${1:?usage: load-cluster.sh <label> <tier>...}"; shift
O="${OUT_DIR:-$(mktemp -d)}/${label}"; mkdir -p "$O"
command -v cygpath >/dev/null 2>&1 && O="$(cygpath -m "$O")"

K="kubectl --context kind-turaq -n turaq-dev"
A=nginx.ingress.kubernetes.io
export K6_INSECURE_SKIP_TLS_VERIFY=true BASE_URL=https://127.0.0.1 HOST_HEADER=dev.turaq.local
export RAMP_SEC="${RAMP_SEC:-20}" HOLD_SEC="${HOLD_SEC:-60}"

restore() {
  $K annotate ingress web $A/limit-rps=20 $A/limit-connections=20 --overwrite
  $K annotate ingress api-auth $A/limit-rps=2 --overwrite
  echo LIMITS_RESTORED
}
trap restore EXIT
$K annotate ingress web $A/limit-rps- $A/limit-connections-
$K annotate ingress api-auth $A/limit-rps-
sleep 10

sample() {
  while true; do
    date -u +"## %FT%TZ"
    $K top pods --no-headers
    $K get hpa api --no-headers
    echo "-- pg_stat_activity (database turaq, by state)"
    $K exec postgres-0 -- psql -U turaq -d turaq -Atc \
      "select coalesce(state,'-'), count(*) from pg_stat_activity where datname='turaq' group by 1 order by 1"
    for ip in $($K get pods -l app.kubernetes.io/name=turaq-pgbouncer -o jsonpath='{.items[*].status.podIP}' 2>/dev/null); do
      echo "-- pgbouncer $ip SHOW POOLS (database|cl_active|cl_waiting|sv_active|sv_idle|maxwait_s)"
      $K exec postgres-0 -- sh -c "PGPASSWORD=\$POSTGRES_PASSWORD psql -h $ip -p 6432 -U turaq -d pgbouncer -At -F'|' -c 'SHOW POOLS'" \
        | awk -F'|' '$1=="turaq" {print $1"|"$3"|"$4"|"$7"|"$10"|"$14}'
    done
    echo "-- host"
    docker stats --no-stream --format '{{.Name}} cpu={{.CPUPerc}} mem={{.MemUsage}}'
    powershell.exe -NoProfile -Command \
      "'host_cpu_percent=' + (Get-CimInstance Win32_Processor | Measure-Object LoadPercentage -Average).Average" 2>/dev/null
    sleep 10
  done
}

for tier in "$@"; do
  start="$(date -u +%FT%TZ)"; echo "start $label $tier $start"
  sample > "$O/$tier-samples.txt" 2>&1 & monitor=$!
  (cd "$ROOT/load-testing/k6" && k6 run -e TIER="$tier" -e SCALE=1 \
    --summary-export "$O/$tier-summary.json" protocol.js) > "$O/$tier-k6.txt" 2>&1 & protocol=$!
  if [ "${BROWSER_VUS:-0}" -gt 0 ]; then
    (cd "$ROOT/load-testing/k6" && WEB_URL=https://dev.turaq.local K6_BROWSER_HEADLESS=true \
      K6_BROWSER_ARGS='host-resolver-rules=MAP dev.turaq.local 127.0.0.1,ignore-certificate-errors' \
      k6 run -e TIER="$tier" --summary-export "$O/$tier-browser-summary.json" browser.js) \
      > "$O/$tier-browser-k6.txt" 2>&1
  fi
  wait "$protocol"
  kill "$monitor" 2>/dev/null
  echo "end $label $tier $(date -u +%FT%TZ)"
  {
    echo "window_start=$start"
    echo "postgres_too_many_clients_lines=$($K logs postgres-0 --since-time="$start" | grep -c 'too many clients')"
    echo "api_log_OperationalError_lines=$($K logs -l app.kubernetes.io/name=turaq-api --since-time="$start" --tail=-1 | grep -c OperationalError)"
    echo "api_log_prepared_statement_errors=$($K logs -l app.kubernetes.io/name=turaq-api --since-time="$start" --tail=-1 | grep -ci 'prepared statement')"
    $K get pods --no-headers
  } > "$O/$tier-after.txt" 2>&1
  python - "$O/$tier-summary.json" <<'PY'
import json, sys
path = sys.argv[1]
data = json.load(open(path, encoding="utf-8"))
data.pop("setup_data", None)
json.dump(data, open(path, "w", encoding="utf-8"), indent=1)
m = data["metrics"]
d = m["http_req_duration"]
print("reqs=%d rps=%.1f failed=%.4f p50=%.0f p95=%.0f p99=%.0f" % (
    m["http_reqs"]["count"], m["http_reqs"]["rate"], m["http_req_failed"]["value"],
    d["p(50)"], d["p(95)"], d["p(99)"]))
PY
  cat "$O/$tier-after.txt"
  [ "$#" -gt 1 ] && sleep 45
done
echo "ALLDONE $O"
