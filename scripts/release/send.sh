#!/usr/bin/env bash
# This step gets only the environment-specific forced-command key.
set -euo pipefail
umask 077
[[ $TARGET =~ ^(dev|prod)$ && $VPS_HOST =~ ^[a-zA-Z0-9][a-zA-Z0-9.-]*$ ]]
[[ -n $VPS_KEY && -n $VPS_KNOWN_HOSTS && -n $RELEASE ]]
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
printf '%s\n' "$VPS_KEY" > "$work/key"
printf '%s\n' "$VPS_KNOWN_HOSTS" > "$work/hosts"
unset VPS_KEY VPS_KNOWN_HOSTS
mkdir -p evidence
printf '%s\n' "$RELEASE" > evidence/release.json
# Bind the identity to this exact digest bundle. Neither JWT nor bearer token is a CLI argument.
python3 - <<'PY' > "$work/input"
import hashlib,json,os,urllib.request
env=os.environ
manifest=env["RELEASE"]
audience="turaq-"+env["TARGET"]+"-"+hashlib.sha256(manifest.encode()).hexdigest()
url=env["ACTIONS_ID_TOKEN_REQUEST_URL"]+"&audience="+audience
request=urllib.request.Request(url,headers={"Authorization":"Bearer "+env["ACTIONS_ID_TOKEN_REQUEST_TOKEN"]})
with urllib.request.urlopen(request,timeout=15) as response:
    print(json.dumps(dict(identity=json.load(response)["value"],manifest=manifest)))
PY
ssh -F /dev/null -T -o BatchMode=yes -o IdentitiesOnly=yes -o ConnectTimeout=15 \
  -o StrictHostKeyChecking=yes -o UserKnownHostsFile="$work/hosts" \
  -o GlobalKnownHostsFile=/dev/null -i "$work/key" "turaq-$TARGET@$VPS_HOST" \
  < "$work/input" | tee evidence/rollout.log
