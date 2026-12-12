# PostgreSQL backups and restore drill

Issue #48. Local kind cluster only.

## Backups

`infra/k8s/components/backup` adds a CronJob, `postgres-backup`, to each app namespace:

- daily at 21:00 UTC (02:00 in Almaty), `pg_dump` custom format, connected to PostgreSQL directly;
- the file is written under a temporary name, checked with `pg_restore --list`, then renamed;
- the newest 7 dumps are kept on the `postgres-backups` PVC (1 GiB).

## Restore drill, executed 2026-12-12 on `turaq-dev`

`scripts/ops/restore-drill.sh` starts a backup job from the CronJob, restores the newest dump into a
throwaway PostgreSQL pod and compares row counts. The live database is only read. Output:
[evidence/backup-restore-drill.txt](evidence/backup-restore-drill.txt).

| Measure | Result |
|---|---|
| Dump size | 688,954 bytes |
| Backup job | 9.5 s |
| Scratch server ready | 6.2 s |
| `pg_restore` | 1.2 s |
| Backup, restore and verification together | 20.2 s |
| Tables compared | 8, all row counts equal, same Alembic revision |

These times are for a database of this size on a laptop. They are not a recovery-time estimate for
production.

## Recovering for real

Not rehearsed: the drill restores beside the live database, never over it. The intended steps:

1. Scale the API to zero so nothing writes.
2. Restore the chosen dump into a new, empty database and check the row counts.
3. Point `database-url` and PgBouncer at it, or rename the databases.
4. Scale the API up and check `/readyz`.

## Limits

- The backup PVC is on the same node as the database. Losing the node or the kind cluster loses both.
  Production needs off-machine storage; the Terraform target uses RDS automated backups.
- Dumps are not encrypted and hold user emails and password hashes.
- Recovery point is up to 24 hours; there is no WAL archiving.
- Nothing alerts when a backup job fails.
