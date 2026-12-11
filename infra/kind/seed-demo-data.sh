#!/usr/bin/env bash
# Seeds demo listings through the public API (via the ingress) so dashboards and evidence have
# realistic payloads. Creates one lister account per run with a password generated here and
# never printed. Usage: infra/kind/seed-demo-data.sh [host] [count]   (default app.turaq.local 30)
set -euo pipefail
HOST=${1:-app.turaq.local}
COUNT=${2:-30}
BASE="https://${HOST}/api/v1"
C=(curl -sk --resolve "${HOST}:443:127.0.0.1" -H 'Content-Type: application/json')
email="seed-$(date +%s)@example.com"
pw="$(openssl rand -hex 16)"

"${C[@]}" -o /dev/null -w 'register %{http_code}\n' -X POST "${BASE}/auth/register" \
  -d "{\"email\":\"${email}\",\"password\":\"${pw}\",\"display_name\":\"Demo lister\",\"role\":\"lister\"}"
sleep 1   # /api/v1/auth is limited to 2 rps at the ingress
token=$("${C[@]}" -X POST "${BASE}/auth/login" -d "{\"email\":\"${email}\",\"password\":\"${pw}\"}" \
  | python -c 'import sys,json; print(json.load(sys.stdin)["access_token"])')

cities=(Almaty Astana Shymkent Karaganda)
codes=""
for i in $(seq 1 "${COUNT}"); do
  city=${cities[$((i % 4))]}
  rooms=$((1 + i % 4))
  rent=$((150000 + i * 7500))
  code=$("${C[@]}" -o /dev/null -w '%{http_code}' -X POST "${BASE}/listings" -H "Authorization: Bearer ${token}" \
    -d "{\"title\":\"${rooms}-room flat #${i} in ${city}\",\"description\":\"Demo listing ${i}, long-term rent.\",\"city\":\"${city}\",\"district\":\"Center\",\"address\":\"Demo street ${i}\",\"rooms\":${rooms},\"area_m2\":$((35 + rooms * 15)),\"rent_kzt\":${rent},\"utilities_included\":false,\"utilities_kzt\":25000,\"deposit_kzt\":${rent},\"commission_pct\":50}")
  codes="${codes} ${code}"
done
echo "create listings, status counts:"
for c in ${codes}; do echo "${c}"; done | sort | uniq -c
