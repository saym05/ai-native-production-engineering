"""Rotate one value in the turaq-secrets Secret of a local namespace and restart what uses it.

Usage: python scripts/ops/rotate_secrets.py <turaq-dev|turaq-prod> <jwt|db|webhook>

New values are generated here and travel only over stdin to kubectl and psql, so they are never in
a file, a process argument list or the output.

* jwt: every issued login token stops working; users sign in again.
* db: changes the PostgreSQL role password, both DSN keys and restarts PgBouncer and the API.
  New database connections fail for the seconds between the password change and the restarts.
* webhook: the Telegram webhook must be registered again with the new value.
"""

from __future__ import annotations

import base64
import json
import secrets
import subprocess
import sys

CONTEXT = "kind-turaq"
KEYS = {"jwt": "jwt-secret", "db": "postgres-password", "webhook": "telegram-webhook-secret"}


def kubectl(namespace: str, *args: str, stdin: str | None = None) -> str:
    result = subprocess.run(
        ["kubectl", "--context", CONTEXT, "-n", namespace, *args],
        input=stdin,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        # stderr only: never echo the manifest that was piped in.
        raise SystemExit(f"kubectl {args[0]} failed: {result.stderr.strip()}")
    return result.stdout


def main() -> None:
    if len(sys.argv) != 3 or sys.argv[1] not in ("turaq-dev", "turaq-prod") or sys.argv[2] not in KEYS:
        raise SystemExit(__doc__)
    namespace, what = sys.argv[1], sys.argv[2]
    secret = json.loads(kubectl(namespace, "get", "secret", "turaq-secrets", "-o", "json"))
    value = secrets.token_hex(24)

    def encode(text: str) -> str:
        return base64.b64encode(text.encode()).decode()

    secret["data"][KEYS[what]] = encode(value)
    if what == "db":
        url = f"postgresql+psycopg://turaq:{value}@postgres:5432/turaq"
        secret["data"]["database-url"] = encode(url)
        kubectl(
            namespace,
            "exec",
            "-i",
            "postgres-0",
            "--",
            "psql",
            "-U",
            "turaq",
            "-d",
            "turaq",
            "-v",
            "ON_ERROR_STOP=1",
            "-q",
            stdin=f"ALTER ROLE turaq PASSWORD '{value}';\n",
        )
    secret["metadata"].pop("resourceVersion", None)
    secret["metadata"].get("annotations", {}).pop("kubectl.kubernetes.io/last-applied-configuration", None)
    kubectl(namespace, "replace", "-f", "-", stdin=json.dumps(secret))
    restart = ["deploy/api", "deploy/worker"]  # both read these values at start
    if what == "db":
        restart.insert(0, "deploy/pgbouncer")
    for target in restart:
        kubectl(namespace, "rollout", "restart", target)
    for target in restart:
        kubectl(namespace, "rollout", "status", target, "--timeout=5m")
    print(f"rotated {what} in {namespace}; restarted {', '.join(restart)}")


if __name__ == "__main__":
    main()
