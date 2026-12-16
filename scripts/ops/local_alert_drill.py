"""Issue #25. Exercise a disposable API process with no external alert destinations."""

import http.client
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import tempfile
import time
from datetime import datetime, timezone

from oncall.responder import Config, Evidence, ListingProbe, build_packet

IMAGE = os.environ.get("TURAQ_DRILL_IMAGE", "turaq-dev-api:drill")


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def probe(port, path):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=0.8)
    try:
        conn.request("GET", path)
        response = conn.getresponse()
        response.read()
        return response.status
    except (OSError, http.client.HTTPException) as exc:
        return type(exc).__name__
    finally:
        conn.close()


def offline(*args):
    raise RuntimeError("External calls disabled for drill")


def drill(docker):
    docker("up", "-d", "--wait", "--wait-timeout", "100")
    port = int(docker("port", "api", "8000").split(":")[-1])
    listing = "/api/v1/listings"
    for path in ("/readyz", listing):
        status = probe(port, path)
        print(utc(), "baseline", path, status, flush=True)
        if status != 200:
            raise RuntimeError("Baseline failed")
    container = docker("ps", "-q", "api")
    if not container or not container.isalnum():
        raise RuntimeError("Expected one disposable API")

    def count():
        return int(
            subprocess.check_output(
                ["docker", "inspect", "-f", "{{.RestartCount}}", container], timeout=10
            )
        )

    before = count()
    start = time.monotonic()
    print(
        utc(),
        "request SIGTERM to disposable uvicorn PID 1",
        "prior restarts",
        before,
        flush=True,
    )
    docker(
        "exec",
        "-T",
        "api",
        "python",
        "-c",
        "import os,signal;os.kill(1,signal.SIGTERM)",
    )
    failures = consecutive = successes = 0
    fired = False
    while time.monotonic() - start < 60:
        status = probe(port, listing)
        elapsed = round(time.monotonic() - start, 3)
        print(utc(), elapsed, listing, status, flush=True)
        if status != 200:
            failures += 1
            consecutive += 1
            successes = 0
            if consecutive == 2 and not fired:
                fired = True
                alert = dict(
                    status="firing",
                    startsAt=utc(),
                    labels=dict(
                        alertname="TuraqApiDownDev",
                        deployment_environment="dev",
                        severity="ticket",
                    ),
                    annotations=dict(
                        summary="LOCAL probe drill: two consecutive GET /api/v1/listings failures"
                    ),
                )
                evidence = Evidence(Config.from_env({}), offline)
                packet, _ = build_packet(
                    alert, evidence, probe=ListingProbe(failures, count() - before)
                )
                print(packet, flush=True)
        else:
            consecutive = 0
            if fired:
                successes += 1
                if successes == 1:
                    first = elapsed
                if successes >= 3 and probe(port, "/readyz") == 200:
                    after = count()
                    if after <= before:
                        raise RuntimeError("No verified container restart")
                    packet, _ = build_packet(
                        alert, evidence, probe=ListingProbe(failures, after - before)
                    )
                    print("Recovery assessment", packet, flush=True)
                    print(
                        utc(),
                        "PASS",
                        "missed probes",
                        failures,
                        "first restored response (s)",
                        first,
                        "three consecutive successes (s)",
                        elapsed,
                        "restart delta",
                        after - before,
                    )
                    return
        time.sleep(0.25)
    raise RuntimeError("Did not verify both detection and recovery")


def main():
    # A Docker-assigned ephemeral mapping can change when PID 1 exits.
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        host_port = sock.getsockname()[1]
    name = "turaq-drill-" + secrets.token_hex(6)
    env = os.environ.copy()
    env.update(DRILL_DB=secrets.token_hex(20), DRILL_JWT=secrets.token_hex(32))
    app = dict(
        image=IMAGE,
        pull_policy="never",
        read_only=True,
        tmpfs=["/tmp"],
        cap_drop=["ALL"],
        environment=dict(
            TURAQ_ENV="dev",
            TURAQ_DATABASE_URL="postgresql+psycopg://turaq:${DRILL_DB}@db:5432/turaq",
            TURAQ_JWT_SECRET="${DRILL_JWT}",
            TURAQ_OTEL_ENABLED="false",
            TURAQ_EXTERNAL_APIS_ENABLED="false",
        ),
    )
    services = dict(
        db=dict(
            image="postgres:17-alpine",
            pull_policy="never",
            tmpfs=["/var/lib/postgresql/data:size=160m"],
            environment=dict(
                POSTGRES_USER="turaq",
                POSTGRES_DB="turaq",
                POSTGRES_PASSWORD="${DRILL_DB}",
            ),
            healthcheck=dict(
                test=["CMD", "pg_isready", "-h", "127.0.0.1", "-U", "turaq"],
                interval="2s",
                retries=25,
            ),
        ),
        migrate=dict(
            **app,
            command=["alembic", "upgrade", "head"],
            healthcheck=dict(disable=True),
            depends_on=dict(db=dict(condition="service_healthy")),
        ),
        api=dict(
            **app,
            command=[
                "uvicorn",
                "app.main:app",
                "--host",
                "0.0.0.0",
                "--port",
                "8000",
                "--no-access-log",
            ],
            ports=[f"127.0.0.1:{host_port}:8000"],
            restart="always",
            depends_on=dict(migrate=dict(condition="service_completed_successfully")),
        ),
    )
    with tempfile.TemporaryDirectory() as folder:
        config = Path(folder) / "compose.json"
        config.write_text(json.dumps(dict(services=services)), encoding="utf8")

        def docker(*args):
            p = subprocess.run(
                ["docker", "compose", "-p", name, "-f", str(config), *args],
                cwd=folder,
                env=env,
                capture_output=True,
                text=True,
                timeout=150,
            )
            if p.returncode:
                raise RuntimeError(
                    f"compose {args[0]} failed in {name}, exit {p.returncode}"
                )
            return p.stdout.strip()

        print(utc(), name, IMAGE, flush=True)
        try:
            drill(docker)
        finally:
            try:
                for line in docker(
                    "logs", "--no-color", "--no-log-prefix", "api"
                ).splitlines():
                    if line.startswith("{") and '"route"' in line:
                        row = json.loads(line)
                        print(
                            json.dumps(
                                {
                                    k: row[k]
                                    for k in (
                                        "route",
                                        "status",
                                        "duration_ms",
                                        "trace_id",
                                        "exc_type",
                                        "level",
                                    )
                                    if k in row
                                }
                            )
                        )
            finally:
                docker("down", "--volumes")
                print(utc(), "Disposed", name)


if __name__ == "__main__":
    main()
