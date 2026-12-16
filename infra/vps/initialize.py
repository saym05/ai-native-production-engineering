"""One-time initialization. Only talk to the root-owned local K3s cluster."""

import json
import secrets
import subprocess
import sys


def create(env):
    password = secrets.token_hex(32)
    objects = [
        (
            "db-owner",
            "kubernetes.io/basic-auth",
            {"username": "turaq", "password": password},
        ),
        (
            "turaq-secrets",
            "Opaque",
            {
                "postgres-password": password,
                "database-url": f"postgresql+psycopg://turaq:{password}@db-rw:5432/turaq",
                "jwt-secret": secrets.token_hex(48),
            },
        ),
    ]
    command = [
        "/usr/local/bin/k3s",
        "kubectl",
        "--kubeconfig=/etc/rancher/k3s/k3s.yaml",
        "-n",
        "turaq-" + env,
    ]
    existing = subprocess.check_output(
        command
        + [
            "get",
            "secret",
            "db-owner",
            "turaq-secrets",
            "--ignore-not-found",
            "-o",
            "name",
        ]
    )
    if existing:
        raise SystemExit(
            "Existing secret detected. Reconcile manually, never overwrite."
        )
    for name, kind, data in objects:
        obj = {
            "apiVersion": "v1",
            "kind": "Secret",
            "type": kind,
            "metadata": {"name": name},
            "stringData": data,
        }
        result = subprocess.run(
            command + ["create", "-f", "-"],
            input=json.dumps(obj).encode(),
            capture_output=True,
        )
        if result.returncode:
            raise SystemExit("Secret initialization incomplete. Reconcile manually.")


if __name__ == "__main__":
    if (
        len(sys.argv) != 3
        or sys.argv[1] != "--initialize-local-k3s"
        or sys.argv[2] not in ("dev", "prod")
    ):
        raise SystemExit("Expected --initialize-local-k3s dev|prod")
    create(sys.argv[2])
