#!/usr/bin/env bash
# Backup and restore drill: take a backup with the CronJob's own spec, restore it into a throwaway
# PostgreSQL pod, and compare per-table row counts with the source. The live database is only read.
#
# Usage: scripts/ops/restore-drill.sh [namespace]      (default turaq-dev)
# Exit code 0 only when every table matches. Run it while the source takes no writes.
set -euo pipefail
export MSYS_NO_PATHCONV=1
NS="${1:-turaq-dev}"
K="kubectl --context ${KUBE_CONTEXT:-kind-turaq} -n ${NS}"
POD=restore-drill
JOB="drill-backup-$(date -u +%H%M%S)"
now() { python -c 'import time; print(time.time())'; }
since() { python -c "print(f'{$(now) - $1:.1f}')"; }

COUNTS_SQL="select table_name, (xpath('/row/c/text()', query_to_xml(format('select count(*) as c from public.%I', table_name), false, true, '')))[1]::text
from information_schema.tables where table_schema = 'public' and table_type = 'BASE TABLE' order by 1"

cleanup() {
  $K delete pod "$POD" --ignore-not-found --wait=false >/dev/null
  $K delete job "$JOB" --ignore-not-found >/dev/null
}
trap cleanup EXIT

echo "# backup and restore drill | namespace ${NS} | $(date -u +%FT%TZ)"
t0=$(now)

source_counts="$($K exec postgres-0 -- psql -U turaq -d turaq -At -F' ' -c "$COUNTS_SQL")"
echo; echo "## source row counts before the backup"; echo "$source_counts"

echo; echo "## backup (job ${JOB} from cronjob/postgres-backup)"
t=$(now)
$K create job "$JOB" --from=cronjob/postgres-backup
$K wait --for=condition=complete "job/$JOB" --timeout=5m
log="$($K logs "job/$JOB")"; echo "$log"
file="$(echo "$log" | awk '/^backup /{print $2}')"
echo "backup job wall time: $(since "$t") s"

echo; echo "## restore into a throwaway pod"
t=$(now)
$K apply -f - <<YAML
apiVersion: v1
kind: Pod
metadata:
  name: ${POD}
  labels: {app.kubernetes.io/name: turaq-restore-drill}
spec:
  restartPolicy: Never
  automountServiceAccountToken: false
  securityContext:
    runAsNonRoot: true
    runAsUser: 70
    runAsGroup: 70
    fsGroup: 70
    seccompProfile: {type: RuntimeDefault}
  containers:
    - name: postgres
      image: postgres:17-alpine
      imagePullPolicy: IfNotPresent
      env:
        - {name: POSTGRES_USER, value: turaq}
        - {name: POSTGRES_DB, value: restored}
        - {name: POSTGRES_PASSWORD, value: "$(openssl rand -hex 24)"}
        - {name: PGDATA, value: /var/lib/postgresql/data/pgdata}
      resources:
        requests: {cpu: 100m, memory: 128Mi}
        limits: {cpu: "1", memory: 512Mi}
      readinessProbe:
        # -h forces TCP: the temporary server that initdb starts only listens on the socket.
        exec: {command: ["pg_isready", "-h", "127.0.0.1", "-U", "turaq", "-d", "restored"]}
        periodSeconds: 2
      securityContext:
        allowPrivilegeEscalation: false
        capabilities: {drop: ["ALL"]}
      volumeMounts:
        - {name: data, mountPath: /var/lib/postgresql/data}
        - {name: backups, mountPath: /backup, readOnly: true}
  volumes:
    - name: data
      emptyDir: {}
    - name: backups
      persistentVolumeClaim: {claimName: postgres-backups, readOnly: true}
YAML
$K wait --for=condition=ready "pod/$POD" --timeout=3m
echo "scratch server ready after $(since "$t") s"
t=$(now)
$K exec "$POD" -- pg_restore -U turaq -d restored --no-owner --exit-on-error "$file"
echo "pg_restore wall time: $(since "$t") s"

restored_counts="$($K exec "$POD" -- psql -U turaq -d restored -At -F' ' -c "$COUNTS_SQL")"
after_counts="$($K exec postgres-0 -- psql -U turaq -d turaq -At -F' ' -c "$COUNTS_SQL")"
echo; echo "## table | source | restored"
join <(echo "$source_counts") <(echo "$restored_counts") | awk '{print $1" | "$2" | "$3}'
echo
echo "alembic revision source:   $($K exec postgres-0 -- psql -U turaq -d turaq -Atc 'select version_num from alembic_version')"
echo "alembic revision restored: $($K exec "$POD" -- psql -U turaq -d restored -Atc 'select version_num from alembic_version')"
echo "total drill time (backup, restore, verification): $(since "$t0") s"
if [ "$source_counts" != "$after_counts" ]; then
  echo "RESULT: INCONCLUSIVE, the source changed during the drill"; exit 2
fi
if [ "$source_counts" != "$restored_counts" ]; then
  echo "RESULT: FAIL, row counts differ"; exit 1
fi
echo "RESULT: PASS, $(echo "$restored_counts" | wc -l) tables match"
