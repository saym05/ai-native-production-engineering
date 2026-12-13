"""Build the run's images, roll them out to the local DEV namespace, and promote the same
images to PROD after a human approval. A failed rollout or smoke check restores the images that
were running before.

Manifests and Dockerfiles come from the trusted checkout; the model supplies only the build
context. Migrations are forward-only, so a rollback restores the code and keeps the schema.
"""

from __future__ import annotations

import json
import os
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from orchestrator.config import REPO_ROOT, child_env

NODE = "turaq-control-plane"
DEPLOYMENTS = {"api": "turaq-api", "worker": "turaq-api", "web": "turaq-web"}
ROLLOUT_TIMEOUT = "180s"
CHANGE_KEY = "turaq.kz/change"  # read by scripts/ops/oncall/responder.py
SMOKE = (
    "import urllib.request as u;"
    "assert u.urlopen('http://127.0.0.1:8000/readyz', timeout=5).status == 200;"
    "assert u.urlopen('http://127.0.0.1:8000/api/v1/listings', timeout=10).status == 200"
)

# (argv, stdin) -> (exit code, combined output)
Runner = Callable[[list[str], str | None], tuple[int, str]]


def subprocess_runner(argv: list[str], stdin: str | None = None) -> tuple[int, str]:
    env = child_env() | {"MSYS_NO_PATHCONV": "1"}
    try:
        proc = subprocess.run(
            argv,
            env=env,
            input=stdin,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=1800,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 127, f"{type(exc).__name__}: {exc}"
    return proc.returncode, (proc.stdout + proc.stderr).strip()


class DeployError(RuntimeError):
    pass


class Deployer(Protocol):
    def deploy_dev(self, source: Path, tag: str) -> dict[str, Any]: ...
    def promote(self, tag: str) -> dict[str, Any]: ...


def default_kubectl() -> list[str]:
    """TURAQ_ORCH_KUBECTL overrides, e.g. to run kubectl inside the kind node when Windows has
    reserved the API server port."""
    custom = os.environ.get("TURAQ_ORCH_KUBECTL", "")
    return custom.split() if custom else ["kubectl", "--context", "kind-turaq"]


@dataclass
class KindDeployer:
    repo_root: Path = REPO_ROOT
    kubectl: list[str] = field(default_factory=default_kubectl)
    run: Runner = subprocess_runner

    def _sh(self, argv: list[str], stdin: str | None = None) -> str:
        code, out = self.run(argv, stdin)
        if code != 0:
            raise DeployError(f"{' '.join(argv[-6:])}: {out[-600:]}")
        return out

    def _k(self, namespace: str, *args: str, stdin: str | None = None) -> str:
        return self._sh([*self.kubectl, "-n", namespace, *args], stdin)

    def build(self, source: Path, tag: str) -> None:
        for name, sub, extra in (
            ("turaq-api", "backend", ["--target", "runtime"]),
            ("turaq-web", "frontend", []),
        ):
            dockerfile = str(self.repo_root / sub / "Dockerfile")
            image = f"{name}:{tag}"
            self._sh(["docker", "build", "-t", image, "-f", dockerfile, *extra, str(source / sub)])
            self.load(image)

    def load(self, image: str) -> None:
        """`kind load` fails with the containerd image store, so stream the image instead."""
        save = subprocess.Popen(
            ["docker", "save", "--platform", "linux/amd64", image], stdout=subprocess.PIPE
        )
        done = subprocess.run(
            ["docker", "exec", "-i", NODE, "ctr", "-n", "k8s.io", "images", "import", "-"],
            stdin=save.stdout,
            capture_output=True,
            check=False,
        )
        if save.wait() != 0 or done.returncode != 0:
            raise DeployError(f"loading {image} failed: {done.stderr[-400:]!r}")

    def images(self, namespace: str) -> dict[str, str]:
        jsonpath = "jsonpath={.spec.template.spec.containers[0].image}"
        return {d: self._k(namespace, "get", f"deploy/{d}", "-o", jsonpath) for d in DEPLOYMENTS}

    def migrate(self, namespace: str, tag: str) -> None:
        """A one-off copy of the migration Job with the new image."""
        job = json.loads(self._k(namespace, "get", "job/api-migrate", "-o", "json"))
        name = f"api-migrate-{tag}"[:63].lower()
        spec = job["spec"]["template"]["spec"]
        for container in spec.get("initContainers", []) + spec["containers"]:
            container["image"] = f"turaq-api:{tag}"
        labels = {
            "app.kubernetes.io/name": "turaq-migrate",
            "app.kubernetes.io/component": "migrate",
        }
        manifest = {
            "apiVersion": "batch/v1",
            "kind": "Job",
            "metadata": {"name": name, "namespace": namespace},
            "spec": {
                "backoffLimit": 2,
                "activeDeadlineSeconds": 300,
                "template": {"metadata": {"labels": labels}, "spec": spec},
            },
        }
        self._k(namespace, "delete", f"job/{name}", "--ignore-not-found")
        self._k(namespace, "apply", "-f", "-", stdin=json.dumps(manifest))
        self._k(namespace, "wait", "--for=condition=complete", f"job/{name}", "--timeout=300s")

    def change_summary(self, source: Path) -> str:
        """The commit being deployed and the files it touched, for the on-call packet."""
        argv = ["git", "-C", str(source), "log", "-1", "--stat=80", "--format=%h %s"]
        code, out = self.run(argv, None)
        return out.strip()[:900] if code == 0 else ""

    def recorded_change(self, namespace: str) -> str:
        key = CHANGE_KEY.replace(".", "\\.")
        jsonpath = f"jsonpath={{.spec.template.metadata.annotations.{key}}}"
        return self._k(namespace, "get", "deploy/api", "-o", jsonpath)

    def set_images(self, namespace: str, images: dict[str, str], change: str = "") -> None:
        for deployment, image in images.items():
            # Image and note in one patch: one rollout, and both come back on rollback.
            template = {
                "metadata": {"annotations": {CHANGE_KEY: change or None}},
                "spec": {"containers": [{"name": deployment, "image": image}]},
            }
            patch = json.dumps({"spec": {"template": template}})
            self._k(namespace, "patch", f"deploy/{deployment}", "-p", patch)
        for deployment in images:
            self._k(
                namespace,
                "rollout",
                "status",
                f"deploy/{deployment}",
                f"--timeout={ROLLOUT_TIMEOUT}",
            )

    def smoke(self, namespace: str) -> None:
        self._k(namespace, "exec", "deploy/api", "--", "python", "-c", SMOKE)

    def roll_out(self, env: str, tag: str, change: str = "") -> dict[str, Any]:
        namespace = f"turaq-{env}"
        started = time.monotonic()
        previous = self.images(namespace)
        previous_change = self.recorded_change(namespace)
        wanted = {d: f"{image}:{tag}" for d, image in DEPLOYMENTS.items()}
        result: dict[str, Any] = {
            "env": env,
            "tag": tag,
            "previous": previous,
            "change": change,
            "ok": False,
            "rolled_back": False,
            "url": f"https://{'dev' if env == 'dev' else 'app'}.turaq.local (local cluster)",
        }
        try:
            self.migrate(namespace, tag)
            self.set_images(namespace, wanted, change)
            self.smoke(namespace)
            result["ok"] = True
        except DeployError as exc:
            result["error"] = str(exc)
            self.set_images(namespace, previous, previous_change)
            self.smoke(namespace)
            result["rolled_back"] = True
        result["seconds"] = round(time.monotonic() - started, 1)
        return result

    def deploy_dev(self, source: Path, tag: str) -> dict[str, Any]:
        self.build(source, tag)
        return self.roll_out("dev", tag, self.change_summary(source))

    def promote(self, tag: str) -> dict[str, Any]:
        """The images DEV ran, not a rebuild."""
        return self.roll_out("prod", tag, self.recorded_change("turaq-dev"))


@dataclass
class FakeDeployer:
    ok: bool = True
    calls: list[tuple[str, str]] = field(default_factory=list)

    def _result(self, env: str, tag: str) -> dict[str, Any]:
        self.calls.append((env, tag))
        error = {} if self.ok else {"error": "rollout timed out"}
        return {
            "env": env,
            "tag": tag,
            "ok": self.ok,
            "rolled_back": not self.ok,
            "url": f"https://{env}.invalid",
            **error,
        }

    def deploy_dev(self, source: Path, tag: str) -> dict[str, Any]:
        return self._result("dev", tag)

    def promote(self, tag: str) -> dict[str, Any]:
        return self._result("prod", tag)
