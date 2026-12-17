"""Check Compose ordering and exercise API replacement against a throwaway database."""

import argparse
import json
import os
import secrets
import subprocess
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROXY = ROOT / "infra/compose/api-proxy.conf"


def check(config):
    services = config["services"]
    if services["web"]["depends_on"]["api"]["condition"] != "service_healthy":
        raise SystemExit("web must wait for a healthy api")
    if "/readyz" not in str(services["api"].get("healthcheck", {})):
        raise SystemExit("expected a database-backed readiness check")
    if (
        "resolver 127.0.0.11" not in PROXY.read_text()
        or "proxy_pass http://$" not in PROXY.read_text()
    ):
        raise SystemExit("expected runtime Docker DNS lookup")


def exercise(config):
    name = "turaq-check-" + secrets.token_hex(6)
    services = {k: config["services"][k] for k in ("web", "api", "migrate", "postgres")}
    for service in services.values():
        service.pop("networks", None)
        service.pop("profiles", None)
        service.pop("ports", None)
        service.pop("build", None)
    # No host DB, inherited URL, named volume, mail or third-party service.
    password = secrets.token_hex(24)
    services["postgres"].update(
        environment=dict(
            POSTGRES_USER="turaq", POSTGRES_PASSWORD=password, POSTGRES_DB="turaq_test"
        ),
        volumes=[],
        tmpfs=["/var/lib/postgresql/data"],
        healthcheck=dict(
            test=["CMD", "pg_isready", "-U", "turaq", "-d", "turaq_test"], interval="1s"
        ),
    )
    for key in ("api", "migrate"):
        services[key]["environment"] = dict(
            TURAQ_DATABASE_URL=f"postgresql+psycopg://turaq:{password}@postgres:5432/turaq_test",
            TURAQ_JWT_SECRET=secrets.token_hex(32),
            TURAQ_ENV="compose",
            TURAQ_EXTERNAL_APIS_ENABLED="false",
            TURAQ_OTEL_ENABLED="false",
        )
    services["api"]["depends_on"] = {
        "migrate": {"condition": "service_completed_successfully"}
    }
    services["web"]["ports"] = ["127.0.0.1::8080"]
    spec = json.dumps({"services": services})

    def compose(*args):
        return subprocess.run(
            ["docker", "compose", "-p", name, "-f", "-", *args],
            cwd=ROOT,
            input=spec,
            capture_output=True,
            text=True,
            check=True,
            timeout=180,
        ).stdout.strip()

    try:
        compose("up", "--no-build", "-d", "web")
        base = "http://" + compose("port", "web", "8080")
        web = compose("ps", "-q", "web")

        def request(path, body=None):
            req = urllib.request.Request(
                base + path,
                data=json.dumps(body).encode() if body else None,
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=4) as response:
                return response.read()

        def ready():
            for _ in range(60):
                try:
                    if isinstance(
                        json.loads(request("/api/v1/listings?page_size=1"))["items"],
                        list,
                    ):
                        return
                except OSError:
                    time.sleep(1)
            raise SystemExit("proxy did not recover")

        ready()
        if b"<html" not in request("/").lower():
            raise SystemExit("missing frontend")
        user = dict(email="compose@example.com", password=secrets.token_hex(20))
        request(
            "/api/v1/auth/register", dict(user, display_name="Compose", role="renter")
        )
        compose("restart", "api")
        ready()
        compose("up", "--force-recreate", "--no-deps", "--no-build", "-d", "api")
        ready()
        if (
            compose("ps", "-q", "web") != web
            or not json.loads(request("/api/v1/auth/login", user))["access_token"]
        ):
            raise SystemExit("unexpected web replacement or failed authentication")
        print("PASS frontend, API, registration, restart, replacement and login")
    finally:
        compose("down", "--volumes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--exercise", action="store_true")
    args = parser.parse_args()
    config = json.loads(
        subprocess.check_output(
            [
                "docker",
                "compose",
                "--env-file",
                os.devnull,
                "--profile",
                "web",
                "config",
                "--format",
                "json",
            ],
            cwd=ROOT,
        )
    )
    check(config)
    if args.exercise:
        exercise(config)
