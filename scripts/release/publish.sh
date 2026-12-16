#!/usr/bin/env bash
set -euo pipefail
[[ $GITHUB_REF == refs/heads/main && $GITHUB_EVENT_NAME == workflow_dispatch ]]
[[ $GITHUB_SHA =~ ^[a-f0-9]{40}$ && $GITHUB_REPOSITORY == saym05/ai-native-production-engineering ]]
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
mkdir -p evidence
export DOCKER_CONFIG="$work/docker"
mkdir -m 700 "$DOCKER_CONFIG"
curl --proto '=https' --proto-redir '=https' -fsSL --retry 3 \
  https://github.com/aquasecurity/trivy/releases/download/v0.77.0/trivy_0.77.0_Linux-64bit.tar.gz -o "$work/scanner"
echo "c9504e6ff8184b91e8e7266c84ad8538f76347f1e5488e07cb083855883cd9a6  $work/scanner" | sha256sum -c -
tar -xzf "$work/scanner" -C "$work" trivy
images=(api web pgbouncer)
contexts=(backend frontend infra/pgbouncer)
tag() { printf 'ghcr.io/%s/turaq-%s:sha-%s' "${GITHUB_REPOSITORY_OWNER,,}" "$1" "$GITHUB_SHA"; }
for i in "${!images[@]}"; do
  name=${images[$i]}
  docker build --platform linux/amd64 --pull --label "org.opencontainers.image.revision=$GITHUB_SHA" \
    --label "org.opencontainers.image.source=https://github.com/$GITHUB_REPOSITORY" \
    -t "$(tag "$name")" "${contexts[$i]}"
  "$work/trivy" image --image-src docker --scanners vuln --severity CRITICAL --exit-code 1 \
    --format json --output "evidence/$name.json" "$(tag "$name")"
done
# No package writes before all scans pass. A rerun must never replace an existing tag.
printf '%s' "$GH_TOKEN" | docker login ghcr.io -u "$GITHUB_ACTOR" --password-stdin
unset GH_TOKEN
for name in "${images[@]}"; do
  if docker manifest inspect "$(tag "$name")" > /dev/null 2>"$work/check"; then
    echo "Release tag exists for $name" >&2
    exit 1
  fi
  grep -Eiq 'no such manifest|manifest unknown|name unknown' "$work/check" || exit 1
done
release=$(jq -cn --arg revision "$GITHUB_SHA" '{revision:$revision}')
for name in "${images[@]}"; do
  image=$(tag "$name")
  docker push "$image" | tee "$work/push"
  digest=$(awk '/digest: sha256:/ {print $3}' "$work/push")
  [[ $digest =~ ^sha256:[0-9a-f]{64}$ ]]
  docker manifest inspect "${image%:*}@$digest" >/dev/null
  release=$(jq -c --arg key "$name" --arg digest "$digest" '.[$key]=$digest' <<< "$release")
done
printf '%s\n' "$release" > evidence/release.json
printf 'release=%s\n' "$release" >> "$GITHUB_OUTPUT"
