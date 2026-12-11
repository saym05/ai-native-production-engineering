#!/usr/bin/env bash
# Captures cluster state and edge-behaviour evidence from the running kind cluster into
# docs/infra/evidence/. Every file starts with the command that produced it.
set -uo pipefail
export MSYS_NO_PATHCONV=1
# pwd -W gives a Windows path (D:/...) under Git Bash, needed because MSYS_NO_PATHCONV is set.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && (pwd -W 2>/dev/null || pwd))"
OUT="${ROOT}/docs/infra/evidence"
K="kubectl --context kind-turaq"
R="--resolve dev.turaq.local:443:127.0.0.1 --resolve app.turaq.local:443:127.0.0.1 --resolve api.turaq.local:443:127.0.0.1 --resolve api.turaq.local:80:127.0.0.1"
mkdir -p "${OUT}"
BIG="$(mktemp)"; command -v cygpath >/dev/null 2>&1 && BIG="$(cygpath -m "${BIG}")"
stamp() { echo "# captured $(date -u +%FT%TZ) from kind cluster 'turaq' ($(${K} version -o json | python -c 'import sys,json; print(json.load(sys.stdin)["serverVersion"]["gitVersion"])'))"; }
run() { echo; echo "\$ $*"; eval "$*" 2>&1; }

for ns in turaq-dev turaq-prod; do
  {
    stamp
    run "${K} get pods,svc,hpa,pdb,ingress -n ${ns} -o wide"
    run "${K} get jobs,statefulsets,pvc -n ${ns}"
  } > "${OUT}/k8s-${ns}.txt"
done

{
  stamp
  run "${K} top pods -n turaq-dev"
  run "${K} top pods -n turaq-prod"
  run "${K} describe hpa -n turaq-dev"
  run "${K} describe hpa -n turaq-prod"
  run "${K} get events -n turaq-dev --field-selector involvedObject.kind=HorizontalPodAutoscaler"
  run "${K} get events -n turaq-prod --field-selector involvedObject.kind=HorizontalPodAutoscaler"
} > "${OUT}/k8s-hpa-describe.txt"

{
  stamp
  run "${K} get pods -A -o wide"
  run "${K} get ingressclass"
  run "helm --kube-context kind-turaq list -A"
} > "${OUT}/k8s-cluster-overview.txt"

{
  stamp
  echo "# All requests go through ingress-nginx on the kind node (host ports 80/443), self-signed TLS (-k)."
  echo "# Hosts are resolved to 127.0.0.1 with curl --resolve; no hosts-file edits needed."
  run "curl -sk ${R} -D - -o /dev/null -H 'Accept-Encoding: gzip' https://api.turaq.local/api/v1/listings"
  run "curl -sk ${R} -D - -o /dev/null -H 'Accept-Encoding: gzip' https://app.turaq.local/api/v1/listings"
  run "curl -sk ${R} -D - -o /dev/null -H 'Accept-Encoding: gzip' https://dev.turaq.local/api/v1/listings"
  run "curl -sk ${R} 'https://api.turaq.local/api/v1/listings?page_size=1'"
  echo; echo "# web host serves the SPA (placeholder build until frontend/ lands)"
  run "curl -sk ${R} -D - https://app.turaq.local/"
  echo; echo "# plain HTTP is redirected to HTTPS"
  run "curl -s ${R} -D - -o /dev/null http://api.turaq.local/api/v1/listings"
  echo; echo "# body size cap on /api/v1/auth (16k): 64 KiB login body"
  run "head -c 65536 /dev/zero | tr '\\\\0' a > ${BIG}; curl -sk ${R} -o /dev/null -w 'status=%{http_code}\\n' -X POST -H 'Content-Type: application/json' --data-binary @${BIG} https://api.turaq.local/api/v1/auth/login"
  echo; echo "# per-route rate limit on /api/v1/auth (2 rps, burst x3): 30 quick logins"
  run "for i in \$(seq 1 30); do curl -sk ${R} -o /dev/null -w '%{http_code} ' -X POST -H 'Content-Type: application/json' -d '{\"email\":\"nobody@example.com\",\"password\":\"wrong-password\"}' https://api.turaq.local/api/v1/auth/login; done; echo"
  echo; echo "# general API limit (20 rps, burst x3) on /api/v1/listings: 300 requests from one curl process, 100 in parallel (~1 s)"
  run "curl -sk -Z --parallel-max 100 ${R} -w '%{http_code}\n' \$(for i in \$(seq 1 300); do echo -o /dev/null https://api.turaq.local/api/v1/listings?page_size=1; done) | sort | uniq -c"
} > "${OUT}/ingress-curl.txt"

echo "evidence written to ${OUT}"
