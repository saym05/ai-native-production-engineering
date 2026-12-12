# Runbooks: top 5 failure modes

Issue #25. Each runbook lists the signal, the first checks, and the fix. Commands assume the local kind cluster (`kubectl config use-context kind-turaq`) and namespace `turaq-prod`; swap the context for the managed cluster once it exists. All diagnosis steps are read-only until the "Fix" line.

## 1. API returns 5xx

- Signal: alert `TuraqApiHigh5xxRatio` (5xx ratio above 5% for 2 min); RED dashboard error panel.
- Check: `kubectl -n turaq-prod logs deploy/api --since=10m | grep '"level": "ERROR"'`; take a `trace_id` from the log and open it in Tempo to find the failing span (SQL, outgoing HTTP, or handler).
- Check recent deploys: `kubectl -n turaq-prod rollout history deploy/api`; `git log --oneline -5 origin/main`.
- Fix: if a deploy in the last 30 min matches the start of the errors, `kubectl -n turaq-prod rollout undo deploy/api`. Otherwise follow the runbook for the failing dependency below.

## 2. Database unavailable or connections exhausted

- Signal: `/readyz` returns 503, pods drop out of the Service; errors mention `OperationalError`, `TimeoutError` (`QueuePool limit`) or `too many connections`.
- Check: `kubectl -n turaq-prod get pods -l app.kubernetes.io/name=turaq-postgres` and `-l app.kubernetes.io/name=turaq-pgbouncer`. The API reaches PostgreSQL through PgBouncer (`pgbouncer:6432`, transaction mode); migrations and backups connect directly.
  - Waiting clients: `kubectl -n turaq-prod exec postgres-0 -- sh -c 'PGPASSWORD=$POSTGRES_PASSWORD psql -h pgbouncer -p 6432 -U turaq -d pgbouncer -c "SHOW POOLS"'` (`cl_waiting`, `maxwait`; the Service picks one of the two replicas).
  - Server side: `kubectl -n turaq-prod exec postgres-0 -- psql -U turaq -c "select state, count(*) from pg_stat_activity group by state"`. Many `idle in transaction` means the API holds transactions while doing other work.
  - `TimeoutError` with `QueuePool` is the API's own pool (10 + 20 per worker, `app/db.py`), not the database.
- Fix: restart a stuck database or PgBouncer pod; if the app pool is exhausted, restart the API (`rollout restart deploy/api`) and lower the offered load. Never delete the PVC. To recover lost or damaged data see [backup-restore-drill.md](backup-restore-drill.md).

## 3. External API down (Nominatim, Overpass, Telegram)

- Signal: warning logs `"<name> attempt N failed"` and `circuit open`; nearby panel shows `available: false`; notifications table grows with `sent_at IS NULL`.
- Check: `SELECT count(*) FROM notifications WHERE sent_at IS NULL;` and provider status pages.
- Fix: nothing to restart; the breaker reopens after its reset window. The worker (`deploy/worker`) retries each message after 30, 60, 120 and 240 s and gives up after 5 attempts. After a long outage, re-queue the given-up rows: `UPDATE notifications SET attempts = 0 WHERE sent_at IS NULL AND attempts >= 5;`. Do not raise retry counts during an outage.

## 4. Latency SLO breach (p95 above 500 ms)

- Signal: alert `TuraqApiHighP95Latency`; RED dashboard duration panel.
- Check: slowest spans in Tempo for `GET /api/v1/listings`; DB CPU; HPA state `kubectl -n turaq-prod get hpa`.
- Fix: if HPA is at max, raise max replicas within the cost budget; if a query is slow, check that `ix_listings_search` is used (`EXPLAIN ANALYZE`), and record the change in the load-test bottleneck log.

## 5. Pod crash loop or failed rollout

- Signal: `CrashLoopBackOff`, readiness never passes, rollout stuck.
- Check: `kubectl -n turaq-prod describe pod <pod>`; `kubectl -n turaq-prod logs <pod> --previous`. Common causes: missing env/secret, migration job not run, image tag wrong.
- Fix: `kubectl -n turaq-prod rollout undo deploy/api`; run the migration job; the PDB keeps at least one pod serving during the rollback.

## Escalation

The on-call message (a mock phone for now, see [alerting.md](alerting.md)) carries a read-only, rule-based diagnosis. For a deeper look on a developer machine use the `otel-incident-triage` skill. A human decides every rollback; agents never change production.
