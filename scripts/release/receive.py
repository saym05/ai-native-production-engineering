"""Forced command on the VPS. Accept only a main-branch Actions release over stdin."""

import argparse
import fcntl
import hashlib
import json
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
REPO = "saym05/ai-native-production-engineering"
ISSUER = "https://token.actions.githubusercontent.com"


def check_release(release):
    if set(release) != {"api", "web", "pgbouncer", "revision"}:
        raise ValueError("unexpected release fields")
    for key, value in release.items():
        if not re.fullmatch(
            "[0-9a-f]{40}" if key == "revision" else "sha256:[0-9a-f]{64}", value
        ):
            raise ValueError("invalid revision or digest")


def authorize(token, raw, env, revision):
    import jwt

    issuer_keys = jwt.PyJWKClient(ISSUER + "/.well-known/jwks")
    claims = jwt.decode(
        token,
        issuer_keys.get_signing_key_from_jwt(token).key,
        algorithms=["RS256"],
        issuer=ISSUER,
        audience="turaq-" + env + "-" + hashlib.sha256(raw.encode()).hexdigest(),
        options={"require": ["exp", "iat", "nbf", "jti"]},
    )
    check_claims(claims, env, revision)


def check_claims(claims, env, revision):
    required = {
        "repository_id": "1489824382",
        "repository": REPO,
        "ref": "refs/heads/main",
        "event_name": "workflow_dispatch",
        "workflow_ref": REPO + "/.github/workflows/release.yml@refs/heads/main",
        "environment": "turaq-" + env,
        "sha": revision,
    }
    if any(claims.get(k) != v for k, v in required.items()):
        raise ValueError("untrusted deployment identity")


def render(args, release_path, part):
    cmd = [
        sys.executable,
        "-B",
        str(ROOT / "infra/vps/render.py"),
        "--profile",
        args.profile,
        "--env",
        args.env,
        "--domain",
        args.domain,
        "--registry",
        args.registry,
        "--release",
        str(release_path),
        "--part",
        part,
    ]
    if args.private:
        cmd.append("--private")
    data = subprocess.check_output(cmd, timeout=60, stderr=subprocess.DEVNULL)
    if not data.strip():
        raise ValueError("empty render")
    return data


def kube(env, *args, data=None):
    subprocess.run(
        [
            "kubectl",
            "--kubeconfig",
            f"/etc/turaq/{env}.kubeconfig",
            "-n",
            "turaq-" + env,
            *args,
        ],
        input=data,
        check=True,
        capture_output=True,
        timeout=680,
    )


def smoke(env, domain):
    host = ("dev." if env == "dev" else "app.") + domain

    def get(host, path):
        return subprocess.check_output(
            [
                "curl",
                "-q",
                "-fsS",
                "--max-time",
                "12",
                "--retry",
                "2",
                "--retry-connrefused",
                "--proto",
                "=https",
                "https://" + host + path,
            ],
            timeout=50,
            stderr=subprocess.DEVNULL,
        )

    if b"<html" not in get(host, "/").lower():
        raise ValueError("invalid frontend")
    for api in [host] if env == "dev" else [host, "api." + domain]:
        if not isinstance(
            json.loads(get(api, "/api/v1/listings?page_size=1"))["items"], list
        ):
            raise ValueError("invalid API response")
    if env == "prod" and json.loads(get("api." + domain, "/readyz"))["status"] != "ok":
        raise ValueError("failed readiness response")


def rollout(args, manifest):
    kube(args.env, "apply", "-f", "-", data=manifest)
    for name in ("pgbouncer", "api", "web", "worker"):
        kube(args.env, "rollout", "status", "deployment/" + name, "--timeout=180s")
    print("All four deployments ready", flush=True)
    smoke(args.env, args.domain)
    print("HTTPS smoke passed", flush=True)


def deploy(args, release, state):
    last = state / "last-good.yaml"
    previous = last.read_bytes() if last.exists() else None
    with tempfile.TemporaryDirectory(dir=state) as directory:
        path = Path(directory) / "release.json"
        path.write_text(json.dumps(release))
        manifest = render(args, path, "workloads")
        migration = render(args, path, "migration")
        candidate = path.with_suffix(".yaml")
        candidate.write_bytes(manifest)
        kube(args.env, "apply", "--dry-run=server", "-f", "-", data=manifest)
        kube(
            args.env,
            "wait",
            "--for=condition=Ready",
            "cluster.postgresql.cnpg.io/db",
            "--timeout=120s",
        )
        kube(args.env, "create", "-f", "-", data=migration)
        kube(
            args.env,
            "wait",
            "--for=condition=complete",
            "job/api-migrate-" + release["revision"][:12],
            "--timeout=620s",
        )
        print("Forward migration complete", flush=True)
        try:
            rollout(args, manifest)
            candidate.replace(last)
        except Exception:
            if not previous:
                print(
                    "No verified baseline. Stop and investigate first installation.",
                    flush=True,
                )
                raise
            print("Rollout failed. Restoring last verified workloads.", flush=True)
            try:
                rollout(args, previous)
            except Exception:
                print("Rollback failed. Escalate immediately.", flush=True)
                raise
            print("Application rollback verified. Release rejected.", flush=True)
            raise


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--env", choices=("dev", "prod"), required=True)
    parser.add_argument("--profile", choices=("reduced", "recommended"), required=True)
    parser.add_argument("--domain", required=True)
    parser.add_argument("--registry", default="ghcr.io/saym05")
    parser.add_argument("--private", action="store_true")
    args = parser.parse_args()
    state = Path("/var/lib/turaq-release") / args.env
    with (state / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        envelope = json.loads(sys.stdin.buffer.read(16385))
        raw = envelope["manifest"]
        release = json.loads(raw)
        check_release(release)
        authorize(envelope["identity"], raw, args.env, release["revision"])
        print("Authorized", args.env, release["revision"], flush=True)
        deploy(args, release, state)


if __name__ == "__main__":
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    try:
        main()
    except Exception as failure:
        # Never send remote stderr, identity claims, responses or cluster details to CI.
        sys.exit("Release stopped: " + type(failure).__name__)
