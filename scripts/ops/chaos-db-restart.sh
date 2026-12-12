#!/usr/bin/env bash
# Chaos drill on turaq-dev: delete the PostgreSQL pod while traffic flows through the ingress and
# measure what users see until the service recovers. The data volume is kept.
# Take a backup first: scripts/ops/restore-drill.sh turaq-dev
set -euo pipefail
export MSYS_NO_PATHCONV=1
DEV="kubectl --context kind-turaq -n turaq-dev"
URL=https://dev.turaq.local/api/v1/listings
log="$(mktemp)"
ts() { date -u +%H:%M:%S.%3N; }
count_rows() { $DEV exec postgres-0 -- psql -U turaq -d turaq -Atc 'select count(*) from listings'; }
restarts() { $DEV get pods -l "$1" -o jsonpath='{range .items[*]}{.metadata.name}{" restarts="}{.status.containerStatuses[0].restartCount}{"\n"}{end}'; }

echo "# chaos drill: delete postgres-0 in turaq-dev under traffic | $(date -u +%FT%TZ)"
echo "# traffic: one GET ${URL} about every 500 ms for 60 s"
rows_before=$(count_rows)
echo "listings before: $rows_before"
restarts app.kubernetes.io/name=turaq-api
restarts app.kubernetes.io/name=turaq-pgbouncer

(
  end=$(( $(date +%s) + 60 ))
  while [ "$(date +%s)" -lt "$end" ]; do
    code=$(curl -sk --max-time 5 --resolve dev.turaq.local:443:127.0.0.1 -o /dev/null -w '%{http_code}' "$URL" || true)
    echo "$(ts) $code"
    sleep 0.5
  done
) > "$log" &
traffic=$!
sleep 10
echo "$(ts) kubectl delete pod postgres-0"
$DEV delete pod postgres-0 --wait=true
$DEV wait --for=condition=ready pod/postgres-0 --timeout=3m
echo "$(ts) postgres-0 Ready again"
wait "$traffic"

echo "## responses by status code"
awk '{print $2}' "$log" | sort | uniq -c
echo "## first and last failed request"
grep -v ' 200$' "$log" | sed -n '1p;$p' || echo "none"
echo "## after"
echo "listings after: $(count_rows)"
restarts app.kubernetes.io/name=turaq-api
restarts app.kubernetes.io/name=turaq-pgbouncer
rm -f "$log"
