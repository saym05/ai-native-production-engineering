#!/usr/bin/env bash
# Run once from an approved, reviewed checkout on a fresh VPS.
set -euo pipefail
[[ $EUID == 0 && ${TURAQ_BOOTSTRAP:-} == install-fresh-k3s ]] || exit 2
[[ ${2:-} =~ ^[a-zA-Z0-9._+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]+$ ]] || exit 2
cd "$(dirname "$0")"
bash preflight.sh "$1"
umask 077
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
fetch() {
  curl --proto '=https' --proto-redir '=https' -fsSL --retry 3 "$1" -o "$tmp/$2"
  echo "$3  $tmp/$2" | sha256sum -c -
}
version=v1.37.3%2Bk3s1
fetch "https://github.com/k3s-io/k3s/releases/download/$version/k3s" k3s 08ff1663d3e1aa392785c3d8928a33b296ccb6753037e00b490ce35a9810ec3c
fetch "https://raw.githubusercontent.com/k3s-io/k3s/$version/install.sh" install.sh ed01f89fd977bf20ac1516bbebf8370bf3ddbaa55dac8aba610956a4c78cc00b
fetch https://github.com/cloudnative-pg/cloudnative-pg/releases/download/v1.31.0/cnpg-1.31.0.yaml cnpg.yaml 8c21ba315125dc9b32f7c7e91dd25afd417b13865d5d4b1fd924b3387a404520
fetch https://github.com/cert-manager/cert-manager/releases/download/v1.21.3/cert-manager.yaml cert.yaml c04a51295adda2b1a775146751f973e787190778c7f35180861d9678876e5c74
install -m 0755 "$tmp/k3s" /usr/local/bin/k3s
install -d -m 0700 /etc/rancher/k3s
printf '%s\n' 'secrets-encryption: true' 'write-kubeconfig-mode: "0600"' > /etc/rancher/k3s/config.yaml
INSTALL_K3S_SKIP_DOWNLOAD=true INSTALL_K3S_EXEC=server sh "$tmp/install.sh"
export KUBECONFIG=/etc/rancher/k3s/k3s.yaml
k() { /usr/local/bin/k3s kubectl "$@"; }
for _ in {1..90}; do
  if k get nodes -o name 2>/dev/null | grep '^node/' >/dev/null; then break; fi
  sleep 2
done
k wait node --all --for=condition=Ready --timeout=180s
k apply -f traefik.yaml
k apply --server-side -f "$tmp/cert.yaml" -f "$tmp/cnpg.yaml"
for ns in cert-manager cnpg-system; do
  k -n "$ns" rollout status deployment --timeout=300s
done
k -n kube-system rollout status deploy/traefik --timeout=300s
k wait --for=condition=Established crd/middlewares.traefik.io --timeout=120s
k apply -f ../k8s/overlays/dev/namespace.yaml -f ../k8s/overlays/prod/namespace.yaml
k create namespace observability
k label namespace observability pod-security.kubernetes.io/enforce=baseline
for mode in staging production; do
  server=https://acme-v02.api.letsencrypt.org/directory
  if [[ $mode == staging ]]; then server=https://acme-staging-v02.api.letsencrypt.org/directory; fi
  k apply -f - <<YAML
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: acme-$mode
spec:
  acme:
    email: "$2"
    server: $server
    privateKeySecretRef:
      name: acme-$mode
    solvers:
      - http01:
          ingress:
            ingressClassName: traefik
YAML
done
k wait clusterissuer/acme-staging clusterissuer/acme-production --for=condition=Ready --timeout=180s
