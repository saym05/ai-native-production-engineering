# Secrets

Issue #48. Applies to the local kind cluster; the cloud target is described in [iac.md](iac.md).

## Rules

- No secret value is committed. `.env.example` holds placeholders; CI runs gitleaks over the whole
  history (`.github/workflows/secret-scan.yml`) and the pre-commit hook does the same for staged
  files.
- Cluster secrets are generated on the machine by `infra/kind/up.sh` with `openssl rand` and stored
  only as Kubernetes Secrets. TLS keys are generated in a temporary directory that is deleted.
- PgBouncer builds its password file at container start into a memory-backed volume.
- Fixed passwords that are in git are local or CI-only placeholders for throwaway databases
  (`docker-compose.yml`, `.env.example`, `ci.yml`). Grafana's `admin/admin` is the image default and
  Grafana is reachable only through `kubectl port-forward`.

## Inventory

| Secret | Where | Used by | Rotation |
|---|---|---|---|
| PostgreSQL password | `turaq-secrets` (`postgres-password`, `database-url`) | postgres, PgBouncer, API, migration Job, backup CronJob | `rotate_secrets.py <ns> db` |
| JWT signing key | `turaq-secrets` (`jwt-secret`) | API | `rotate_secrets.py <ns> jwt`; signs everyone out |
| Telegram webhook secret | `turaq-secrets` (`telegram-webhook-secret`) | API | `rotate_secrets.py <ns> webhook`, then register the webhook again |
| Telegram bot token | optional key `telegram-bot-token`; optional Secret `oncall-telegram` for alerts | API, on-call helper | revoke in @BotFather, replace the Secret, restart |
| Model API key (optional) | `oncall-telegram` key `ANTHROPIC_API_KEY` | on-call helper | revoke in the provider console, replace the Secret |

Rotate after a suspected leak, when someone with cluster access leaves, and otherwise every 90 days.

```bash
python scripts/ops/rotate_secrets.py turaq-dev jwt
python scripts/ops/rotate_secrets.py turaq-dev db
```

The `db` and `jwt` rotations were executed on `turaq-dev`: the API answered 200 before and after,
the old database password was rejected and the new one accepted
([evidence/secret-rotation.txt](evidence/secret-rotation.txt)). The `webhook` rotation has not been
run.

After a `db` rotation the running `postgres-0` pod still has the old value in its
`POSTGRES_PASSWORD` variable, which the image only reads when the volume is first created. Commands
that reuse it (such as `SHOW POOLS` in the runbook) work again after the pod is restarted.

## Limits

- Kubernetes Secrets in kind are base64 in etcd, not encrypted at rest. The Terraform target turns
  on KMS envelope encryption for EKS and keeps the database password in AWS Secrets Manager.
- There is no External Secrets or Sealed Secrets controller. Nothing secret is stored in git, so
  there is nothing to seal; a second operator or a GitOps setup would need one.
- GitHub Actions uses no cloud credentials today. The OIDC role for image pushes exists only as
  Terraform code.
