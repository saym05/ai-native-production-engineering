#!/usr/bin/env bash
# Game-day drill 1: kill one API pod in turaq-prod while traffic flows through the ingress,
# then time how long the ReplicaSet takes to bring a replacement to Ready.
# Writes docs/infra/evidence/chaos-pod-kill.txt.
set -uo pipefail
export MSYS_NO_PATHCONV=1
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && (pwd -W 2>/dev/null || pwd))"
OUT="${ROOT}/docs/infra/evidence/chaos-pod-kill.txt"
NS=turaq-prod
SEL=app.kubernetes.io/name=turaq-api
K="kubectl --context kind-turaq -n ${NS}"
URL=https://api.turaq.local/api/v1/listings
TRAFFIC_LOG="$(mktemp)"
now_ms() { python -c 'import time; print(int(time.time()*1000))'; }
ts() { date -u +%H:%M:%S.%3N; }

ready_pods() {
  ${K} get pods -l "${SEL}" -o jsonpath='{range .items[*]}{.metadata.name}{" "}{.status.containerStatuses[0].ready}{"\n"}{end}'
}

{
  echo "# chaos drill: delete one api pod in ${NS} under traffic | $(date -u +%FT%TZ)"
  echo "# traffic: 1 request every ~200 ms to ${URL} through ingress-nginx for 45 s"
  echo
  echo "## before"
  ${K} get pods -l "${SEL}" -o wide
  before="$(${K} get pods -l "${SEL}" -o jsonpath='{.items[*].metadata.name}')"
  victim="$(echo "${before}" | awk '{print $1}')"

  # Background traffic through the ingress.
  (
    end=$(( $(date +%s) + 45 ))
    while [ "$(date +%s)" -lt "${end}" ]; do
      code=$(curl -sk --max-time 3 --resolve api.turaq.local:443:127.0.0.1 -o /dev/null -w '%{http_code}' "${URL}")
      echo "$(ts) ${code}"
      sleep 0.2
    done
  ) > "${TRAFFIC_LOG}" &
  traffic_pid=$!
  sleep 5

  echo
  echo "## kill"
  t_kill=$(now_ms)
  echo "$(ts) kubectl delete pod ${victim} --wait=false"
  ${K} delete pod "${victim}" --wait=false

  # Poll until a pod that did not exist before is Ready.
  replacement=""; t_created=""; t_ready=""
  for _ in $(seq 1 240); do
    while read -r name ready; do
      [ -z "${name}" ] && continue
      case " ${before} " in *" ${name} "*) continue ;; esac
      if [ -z "${replacement}" ]; then replacement="${name}"; t_created=$(now_ms); echo "$(ts) replacement pod seen: ${name}"; fi
      if [ "${name}" = "${replacement}" ] && [ "${ready}" = "true" ]; then t_ready=$(now_ms); fi
    done < <(ready_pods)
    [ -n "${t_ready}" ] && break
    sleep 0.25
  done
  echo "$(ts) replacement ${replacement} Ready"

  wait "${traffic_pid}"
  echo
  echo "## after"
  ${K} get pods -l "${SEL}" -o wide
  echo
  echo "## timings (client-side polling, 250 ms resolution)"
  echo "kill -> replacement pod object seen : $(( t_created - t_kill )) ms"
  echo "kill -> replacement Ready           : $(( t_ready - t_kill )) ms"
  echo
  echo "## traffic during the drill (status code counts, $(wc -l < "${TRAFFIC_LOG}") requests)"
  awk '{print $2}' "${TRAFFIC_LOG}" | sort | uniq -c
  echo
  echo "## non-200 responses (if any)"
  grep -v ' 200$' "${TRAFFIC_LOG}" || echo "none"
  echo
  echo "## events"
  ${K} get events --sort-by=.lastTimestamp --field-selector involvedObject.kind=Pod | tail -15
} > "${OUT}" 2>&1
rm -f "${TRAFFIC_LOG}"
cat "${OUT}"
