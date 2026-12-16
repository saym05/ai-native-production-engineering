"""Disposable, loopback-only DEV preview when no local kind cluster is available."""

from __future__ import annotations

import http.client
import re
import secrets
import subprocess
import time
from pathlib import Path
from typing import Any

from orchestrator.config import REPO_ROOT, qa_env
from orchestrator.deploy import DeployError


class ComposePreview:
    def __init__(self, tag: str) -> None:
        if not re.fullmatch("[a-z0-9]{1,48}", tag):
            raise DeployError("Invalid DEV preview tag")
        self.tag = tag
        self.project = f"turaq-dev-{tag}"
        self.env = qa_env() | {
            "TURAQ_PREVIEW_TAG": tag,
            "TURAQ_PREVIEW_DB": secrets.token_hex(24),
            "TURAQ_PREVIEW_JWT": secrets.token_hex(32),
        }
        self.compose = [
            "compose",
            "-p",
            self.project,
            "-f",
            str(REPO_ROOT / "infra/compose/dev.yaml"),
        ]

    def docker(self, *args: str) -> str:
        try:
            proc = subprocess.run(
                ["docker", *args],
                capture_output=True,
                text=True,
                encoding="utf8",
                errors="replace",
                env=self.env,
                timeout=900,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise DeployError("Docker unavailable or timed out") from exc
        if proc.returncode:
            raise DeployError(f"Docker {args[0]} failed for {self.project}. Inspect local logs.")
        return proc.stdout.strip()

    def start(self, source: Path) -> dict[str, Any]:
        if self.docker(*self.compose, "ps", "--all", "--quiet"):
            raise DeployError("Preview already exists. Select a fresh tag.")
        for image, folder in (("api", "backend"), ("web", "frontend")):
            self.docker(
                "build",
                "-t",
                f"turaq-dev-{image}:{self.tag}",
                "-f",
                str(REPO_ROOT / folder / "Dockerfile"),
                str(source / folder),
            )
        try:
            self.docker(*self.compose, "up", "-d", "--wait", "--wait-timeout", "150")
            address = self.docker(*self.compose, "port", "web", "8080")
            if not re.fullmatch(r"127\.0\.0\.1:[0-9]{1,5}", address):
                raise DeployError("Expected a local-only port")
            smoke(int(address.split(":")[1]))
        except DeployError:
            self.docker(*self.compose, "down")
            raise
        return {
            "ok": True,
            "env": "dev",
            "tag": self.tag,
            "url": f"http://{address}",
            "project": self.project,
            "promotable": False,
            "rolled_back": False,
        }


def smoke(port: int) -> None:
    for _ in range(15):
        try:
            for route in ("/", "/api/v1/listings"):
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=4)
                try:
                    conn.request("GET", route)
                    response = conn.getresponse()
                    if response.status != 200 or not response.read():
                        raise OSError("preview not ready")
                finally:
                    conn.close()
            return
        except (OSError, http.client.HTTPException):
            time.sleep(1)
    raise DeployError("DEV web/API smoke failed")


class ComposeDeployer:
    def deploy_dev(self, source: Path, tag: str) -> dict[str, Any]:
        return ComposePreview(tag).start(source)

    def promote(self, tag: str) -> dict[str, Any]:
        raise DeployError("A Compose preview cannot be promoted to PROD")
