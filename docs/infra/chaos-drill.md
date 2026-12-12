# Chaos drill: lose the database pod

Issue #25. Executed 2026-12-12 on `turaq-dev` (kind). Script: `scripts/ops/chaos-db-restart.sh`.

**Experiment.** Delete `postgres-0` while one `GET /api/v1/listings` is sent through the ingress
about every 500 ms for 60 s. **Expectation:** errors only while PostgreSQL is down (a few seconds),
no API or PgBouncer restarts, no lost rows. A backup had been taken and restore-tested first
([backup-restore-drill.md](backup-restore-drill.md)).

| Run | PostgreSQL Ready again after | Failed requests | Last failure | Rows before / after |
|---|---|---|---|---|
| 1 | 4.8 s | 29 of 51 (22 x 503, 6 x 500, 1 timeout) | 37 s after the delete | 930 / 930 |
| 2, after the fix | 4.7 s | 2 of 51 (2 timeouts) | 14 s after the delete | 930 / 930 |

Output: [run 1](evidence/chaos-db-restart-before-fix.txt),
[PgBouncer log of run 1](evidence/chaos-pgbouncer-log-before-fix.txt),
[run 2](evidence/chaos-db-restart.txt). No API or PgBouncer container restarted.

## Finding

The expectation failed in run 1: the service stayed broken for about 32 s after the database was
back. The `postgres` Service is headless, so while the pod was gone its name did not resolve.
PgBouncer cached `server DNS lookup failed` and kept returning it, API readiness failed on every
pod, and ingress answered 503. Adding PgBouncer had introduced this.

**Fix:** PgBouncer now connects to a second Service, `postgres-backend`, which has a virtual IP and
therefore always resolves, and `server_login_retry` is 2 s instead of 15 s. Both changes were applied
together, so their separate effects are not known. Each run was done once.

## Still open

- Requests in flight during the outage hang until the client gives up (the 2 timeouts).
- The database is a single pod; any restart is an outage. Production needs a managed multi-AZ
  database.
- No alert covers this: it was shorter than every rule's window.
