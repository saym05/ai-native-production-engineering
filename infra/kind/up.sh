#!/usr/bin/env bash
# Bring up the local Turaq platform on kind:
#   kind cluster "turaq" -> metrics-server -> observability (grafana/otel-lgtm) -> ingress-nginx
#   -> local images -> TLS + app secrets (generated at runtime, never committed)
#   -> dev and prod overlays -> wait for migrations and rollouts.
# Needs: docker, kind, kubectl, helm, openssl. Safe to re-run.
#
# Usage: infra/kind/up.sh            # everything
#        SKIP_BUILD=1 infra/kind/up.sh   # reuse already-built turaq-*:local images
set -euo pipefail
export MSYS_NO_PATHCONV=1   # Git Bash on Windows: do not rewrite /CN=... or container paths

# pwd -W gives a Windows path (D:/...) under Git Bash, needed because MSYS_NO_PATHCONV is set.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && (pwd -W 2>/dev/null || pwd))"
CLUSTER=turaq
CTX="kind-${CLUSTER}"
K="kubectl --context ${CTX}"
INGRESS_CHART_VERSION=4.15.1
METRICS_CHART_VERSION=3.14.0
LGTM_IMAGE=grafana/otel-lgtm:0.43.0
PG_IMAGE=postgres:17-alpine
ENVS=(dev prod)

log() { printf '\n==> %s\n' "$*"; }

# ---------- 1. cluster ----------
if ! kind get clusters 2>/dev/null | grep -qx "${CLUSTER}"; then
  log "creating kind cluster ${CLUSTER}"
  kind create cluster --config "${ROOT}/infra/kind/cluster.yaml" --wait 120s
else
  log "kind cluster ${CLUSTER} already exists"
fi

# kind v0.33 / kindest/node v1.37.0 on Docker Desktop (Windows): the preloaded
# kindest/local-path-helper image fails to unpack ("archive/tar: invalid tar header"), so PVCs
# never bind. Point the local-path provisioner's helper pod at busybox instead.
log "patching local-path provisioner helper image to busybox:1.37"
docker exec "${CLUSTER}-control-plane" crictl pull docker.io/library/busybox:1.37 >/dev/null
${K} -n local-path-storage get cm local-path-config -o json \
  | sed -E 's#docker.io/kindest/local-path-helper:[^"\\ ]+#docker.io/library/busybox:1.37#' \
  | ${K} apply -f -
${K} -n local-path-storage rollout restart deploy/local-path-provisioner

# ---------- 2. images ----------
if [[ -z "${SKIP_BUILD:-}" ]]; then
  log "building turaq-pgbouncer:local"
  docker build -t turaq-pgbouncer:local "${ROOT}/infra/pgbouncer"
  log "building turaq-api:local"
  docker build -t turaq-api:local --target runtime "${ROOT}/backend"
  if [[ -f "${ROOT}/frontend/package.json" ]]; then
    log "building turaq-web:local from frontend/"
    docker build -t turaq-web:local "${ROOT}/frontend"
  else
    # frontend/ source is not on this branch yet. Build a PLACEHOLDER web image from the real
    # frontend/nginx.conf so the web Deployment, probes and ingress routing can be exercised.
    log "frontend/package.json missing: building PLACEHOLDER turaq-web:local (real nginx.conf, stub index.html)"
    docker build -t turaq-web:local -f - "${ROOT}/frontend" <<'EOF'
FROM nginxinc/nginx-unprivileged:1.29-alpine@sha256:0c79d56aee561a1d81c63f00eee5fb5fe29279560cdc55e91425133104c7fbe6
USER root
RUN apk upgrade --no-cache \
 && printf '<!doctype html><title>Turaq</title><p>Turaq web placeholder: frontend build not on this branch yet.</p>\n' > /usr/share/nginx/html/index.html
COPY nginx.conf /etc/nginx/conf.d/default.conf
USER 101
EOF
  fi
fi
ALERTMANAGER_IMAGE="prom/alertmanager:v0.28.1"
ONCALL_IMAGE="python:3.12-slim"
for img in "${PG_IMAGE}" "${LGTM_IMAGE}" "${ALERTMANAGER_IMAGE}" "${ONCALL_IMAGE}"; do
  docker image inspect "${img}" >/dev/null 2>&1 || docker pull "${img}"
done
log "loading images into kind"
# `kind load docker-image` fails with "content digest ... not found" when Docker uses the
# containerd image store (multi-platform index + attestations). Export a single platform and
# import it into the node's containerd directly.
node="${CLUSTER}-control-plane"
for img in turaq-api:local turaq-web:local turaq-pgbouncer:local "${PG_IMAGE}" "${LGTM_IMAGE}" \
  "${ALERTMANAGER_IMAGE}" "${ONCALL_IMAGE}"; do
  echo "loading ${img}"
  docker save --platform linux/amd64 "${img}" \
    | docker exec -i "${node}" ctr --namespace=k8s.io images import --digests --snapshotter=overlayfs - >/dev/null
done

# ---------- 3. metrics-server (HPA source) ----------
log "installing metrics-server"
helm --kube-context "${CTX}" upgrade --install metrics-server metrics-server \
  --repo https://kubernetes-sigs.github.io/metrics-server/ --version "${METRICS_CHART_VERSION}" \
  --namespace kube-system \
  --set 'args={--kubelet-insecure-tls}' \
  --wait --timeout 5m

# ---------- 4. observability backend ----------
log "deploying grafana/otel-lgtm to namespace observability (local only)"
# The on-call helper has read-only Roles in the app namespaces, so they must exist first.
for env in "${ENVS[@]}"; do
  ${K} apply -f "${ROOT}/infra/k8s/overlays/${env}/namespace.yaml"
done
${K} apply -k "${ROOT}/infra/k8s/observability"

# ---------- 5. ingress-nginx ----------
log "installing ingress-nginx"
helm --kube-context "${CTX}" upgrade --install ingress-nginx ingress-nginx \
  --repo https://kubernetes.github.io/ingress-nginx --version "${INGRESS_CHART_VERSION}" \
  --namespace ingress-nginx --create-namespace \
  -f "${ROOT}/infra/kind/ingress-nginx-values.yaml" \
  --wait --timeout 5m

# ---------- 6. namespaces, TLS and app secrets (generated here, never in git) ----------
for env in "${ENVS[@]}"; do
  ${K} apply -f "${ROOT}/infra/k8s/overlays/${env}/namespace.yaml"
done

TLS_DIR="$(mktemp -d)"
command -v cygpath >/dev/null 2>&1 && TLS_DIR="$(cygpath -m "${TLS_DIR}")"   # Git Bash: D:/... path for kubectl.exe
trap 'rm -rf "${TLS_DIR}"' EXIT
log "generating a self-signed certificate for *.turaq.local (local only, not committed)"
openssl req -x509 -nodes -newkey rsa:2048 -days 30 \
  -keyout "${TLS_DIR}/tls.key" -out "${TLS_DIR}/tls.crt" \
  -subj "/CN=turaq.local/O=Turaq local" \
  -addext "subjectAltName=DNS:turaq.local,DNS:*.turaq.local" >/dev/null 2>&1
for ns in turaq-dev turaq-prod; do
  ${K} -n "${ns}" create secret tls turaq-tls \
    --cert "${TLS_DIR}/tls.crt" --key "${TLS_DIR}/tls.key" \
    --dry-run=client -o yaml | ${K} apply -f -
done

rand() { openssl rand -hex 24; }
for env in "${ENVS[@]}"; do
  ns="turaq-${env}"
  if ${K} -n "${ns}" get secret turaq-secrets >/dev/null 2>&1; then
    echo "secret ${ns}/turaq-secrets exists, keeping it (the postgres volume was initialised with it)"
    continue
  fi
  pg_pw="$(rand)"
  ${K} -n "${ns}" create secret generic turaq-secrets \
    --from-literal=postgres-password="${pg_pw}" \
    --from-literal=database-url="postgresql+psycopg://turaq:${pg_pw}@postgres:5432/turaq" \
    --from-literal=jwt-secret="$(rand)" \
    --from-literal=telegram-webhook-secret="$(rand)"
done

# ---------- 7. workloads ----------
for env in "${ENVS[@]}"; do
  ns="turaq-${env}"
  log "applying overlay ${env} -> ${ns}"
  ${K} -n "${ns}" delete job api-migrate --ignore-not-found
  ${K} apply -k "${ROOT}/infra/k8s/overlays/${env}"
done

for env in "${ENVS[@]}"; do
  ns="turaq-${env}"
  log "waiting for ${ns}"
  ${K} -n "${ns}" rollout status statefulset/postgres --timeout=5m
  ${K} -n "${ns}" rollout status deployment/pgbouncer --timeout=5m
  ${K} -n "${ns}" wait --for=condition=complete job/api-migrate --timeout=5m
  ${K} -n "${ns}" rollout status deployment/api --timeout=5m
  ${K} -n "${ns}" rollout status deployment/worker --timeout=5m
  ${K} -n "${ns}" rollout status deployment/web --timeout=5m
done
${K} -n observability rollout status deployment/lgtm --timeout=10m

cat <<'EOF'

Turaq is up. Add to your hosts file (C:\Windows\System32\drivers\etc\hosts or /etc/hosts):
  127.0.0.1 dev.turaq.local app.turaq.local api.turaq.local
or use curl --resolve, e.g.:
  curl -k --resolve api.turaq.local:443:127.0.0.1 https://api.turaq.local/api/v1/listings
Grafana (local only, admin/admin): kubectl --context kind-turaq -n observability port-forward svc/lgtm 13000:3000
EOF
