#!/usr/bin/env bash
# Fire one alert on purpose and follow it to the phone: scale the dev API to zero, wait for the
# message, then scale it back. Touches turaq-dev only.
set -euo pipefail
export MSYS_NO_PATHCONV=1
K="kubectl --context kind-turaq"
DEV="$K -n turaq-dev"
OBS="$K -n observability"
prom() { $OBS exec deploy/lgtm -- curl -s 'http://localhost:9090/api/v1/alerts'; echo; }

echo "# alert drill | turaq-dev | $(date -u +%FT%TZ)"
echo "## active alerts before (expected: none for dev)"; prom
replicas="$($DEV get deploy api -o jsonpath='{.spec.replicas}')"
restore() { $DEV scale deploy/api --replicas="$replicas" >/dev/null; }
trap restore EXIT

start=$(date +%s); since="$(date -u +%FT%TZ)"
echo "## $since scale deploy/api ${replicas} -> 0"
$DEV scale deploy/api --replicas=0
for _ in $(seq 1 96); do
  message="$($OBS logs deploy/mock-telegram --since-time="$since")"
  [ -n "$message" ] && break
  sleep 5
done
[ -n "$message" ] || { echo "RESULT: FAIL, no phone message within 8 minutes"; prom; exit 1; }
echo "## phone message received after $(( $(date +%s) - start )) s (polled every 5 s)"
echo "$message"
echo "## active alerts"; prom
echo "## evidence packet from the on-call helper"
$OBS logs deploy/oncall --since-time="$since"
restore
$DEV rollout status deploy/api --timeout=5m
echo "## restored $(date -u +%FT%TZ), outage lasted $(( $(date +%s) - start )) s"
