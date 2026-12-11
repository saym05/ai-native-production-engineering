#!/usr/bin/env bash
# Usage: load-testing/run-tier.sh 1K [SCALE]   (env BASE_URL, HOST_HEADER, WEB_URL, BROWSER_VUS)
# Runs protocol and browser users together and writes JSON summaries to load-testing/results/<tier>/.
set -euo pipefail
TIER=${1:?tier}; SCALE=${2:-1}
OUT="$(dirname "$0")/results/${TIER}"; mkdir -p "$OUT"
cd "$(dirname "$0")/k6"
k6 run -e TIER="$TIER" -e SCALE="$SCALE" --summary-export "../results/${TIER}/protocol-summary.json" protocol.js | tee "../results/${TIER}/protocol.txt" &
P1=$!
if [ -n "${WEB_URL:-}" ]; then
  K6_BROWSER_HEADLESS=true k6 run -e TIER="$TIER" --summary-export "../results/${TIER}/browser-summary.json" browser.js | tee "../results/${TIER}/browser.txt" &
  P2=$!; wait $P2 || true
fi
wait $P1 || true
# k6 puts setup() data (test JWTs) into summaries: strip it before anything is copied or committed.
for f in "../results/${TIER}"/*-summary.json; do
  [ -f "$f" ] && python -c "import json,sys;p=sys.argv[1];d=json.load(open(p));d.pop('setup_data',None);json.dump(d,open(p,'w'),indent=1)" "$f"
done
