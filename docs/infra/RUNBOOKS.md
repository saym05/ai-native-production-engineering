# Runbooks: top 5 failure modes

Issue #25. Each runbook lists the signal, the first checks, and the fix. Commands assume the local kind cluster (`kubectl config use-context kind-turaq`) and namespace `turaq-prod`; swap the context for the managed cluster once it exists. All diagnosis steps are read-only until the "Fix" line.

## 1. API returns 5xx

- Signal: alert `TuraqHighErrorRate` (5xx ratio above 5% for 2 min); RED dashboard error panel.
- Check: `kubectl -n turaq-prod logs deploy/api --since=10m | grep '"level": "ERROR"'`; take a `trace_id` from the log and open it in Tempo to find the failing span (SQL, outgoing HTTP, or handler).
- Check recent deploys: `kubectl -n turaq-prod rollout history deploy/api`; `git log --oneline -5 origin/main`.
- Fix: if a deploy in the last 30 min matches the start of the errors, `kubectl -n turaq-prod rollout undo deploy/api`. Otherwise follow the runbook for the failing dependency below.

## 2. Database unavailable or connections exhausted

- Signal: `/readyz` returns 503, pods drop out of the Service; errors mention `OperationalError` or `too many connections`.
- Check: `kubectl -n turaq-prod get pods -l app=postgres`; connection count `SELECT count(*) FROM pg_stat_activity;`. Pool size per API worker is 10 + 20 overflow (`app/db.py`), so connections ≈ pods × workers × 30 at worst.
- Fix: restart a stuck database pod; if exhaustion, lower HPA max or pool size, and plan PgBouncer (tracked as an infra gap). Never delete the PVC.

## 3. External API down (Nominatim, Overpass, Telegram)

- Signal: warning logs `"<name> attempt N failed"` and `circuit open`; nearby panel shows `available: false`; notifications table grows with `sent_at IS NULL`.
- Check: `SELECT count(*) FROM notifications WHERE sent_at IS NULL;` and provider status pages.
- Fix: nothing to restart; the breaker reopens after its reset window and the outbox retries up to 5 times. If Telegram is down for hours, re-run delivery later (`deliver_pending`). Do not raise retry counts during an outage.

## 4. Latency SLO breach (p95 above 500 ms)

- Signal: alert `TuraqHighLatencyP95`; RED dashboard duration panel.
- Check: slowest spans in Tempo for `GET /api/v1/listings`; DB CPU; HPA state `kubectl -n turaq-prod get hpa`.
- Fix: if HPA is at max, raise max replicas within the cost budget; if a query is slow, check that `ix_listings_search` is used (`EXPLAIN ANALYZE`), and record the change in the load-test bottleneck log.

## 5. Pod crash loop or failed rollout

- Signal: `CrashLoopBackOff`, readiness never passes, rollout stuck.
- Check: `kubectl -n turaq-prod describe pod <pod>`; `kubectl -n turaq-prod logs <pod> --previous`. Common causes: missing env/secret, migration job not run, image tag wrong.
- Fix: `kubectl -n turaq-prod rollout undo deploy/api`; run the migration job; the PDB keeps at least one pod serving during the rollback.

## Escalation

The on-call phone alert carries a read-only diagnosis from the `otel-incident-triage` skill. A human decides every rollback; agents never change production.
