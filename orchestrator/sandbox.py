"""Docker sandbox for everything that runs model output: the LLM nodes and the QA gate.

What a sandboxed process gets: the run's worktree (its `.git` pointer read-only), a tmpfs, and
for LLM nodes one Claude credential. What it does not get: the host filesystem, the gh login,
SSH keys, other environment variables, Linux capabilities, or a network route. The only way out
is a proxy, offered to LLM nodes, that connects to api.anthropic.com and nothing else.

Limits of this design: containers share the Docker Desktop VM kernel, and the LLM node holds
the Claude credential it uses, so model-run code could read that one credential.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from orchestrator.config import REPO_ROOT, child_env
from orchestrator.llm import ClaudeCliDriver, LLMResult, parse_claude_json
from orchestrator.tools import CmdResult, QAReport

IMAGE = "turaq-sandbox:local"
NETWORK = "turaq-sbx"  # created with --internal: no route off the host
PROXY = "turaq-sbx-proxy"
DATABASE = "turaq-sbx-pg"
PG_IMAGE = "postgres:17-alpine"
# The only host environment variables that may enter, and only for LLM nodes.
CREDENTIALS = ("CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY")
TEST_DATABASE_URL = f"postgresql+psycopg://turaq:turaq-local@{DATABASE}:5432/turaq_test"

DATABASE_ENV = {
    "TURAQ_DATABASE_URL": TEST_DATABASE_URL,
    "TURAQ_TEST_DATABASE_URL": TEST_DATABASE_URL,
}

SANDBOX_BACKEND_CMD = (
    "ruff check . && ruff format --check . && mypy app && pytest -q -p no:cacheprovider"
    " && alembic upgrade head && alembic check && python -m scripts.export_openapi"
)
SANDBOX_FRONTEND_CMD = "npm run -s lint && npm run -s typecheck && npm run -s test"


def docker(*args: str, timeout: int = 1800, stdin: str | None = None) -> CmdResult:
    try:
        proc = subprocess.run(
            ["docker", *args],
            env=child_env(),
            input=stdin,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return CmdResult(127, f"{type(exc).__name__}: {exc}")
    return CmdResult(proc.returncode, (proc.stdout + proc.stderr).strip())


def run_args(
    worktree: Path,
    command: list[str],
    *,
    workdir: str = "/work",
    llm: bool = False,
    env: dict[str, str] | None = None,
) -> list[str]:
    """The `docker run` arguments. Pure apart from the `.git` check, so tests can read them."""
    args = [
        "run",
        "--rm",
        "-i",
        "--user=1000:1000",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--read-only",
        "--tmpfs=/tmp:rw,exec,size=1g",
        "--pids-limit=512",
        "--memory=3g",
        "--cpus=2",
        f"--network={NETWORK}",
        "-v",
        f"{worktree}:/work",
    ]
    # Dependencies installed on the host are for another platform; hide them behind empty
    # directories so the ones baked into the image are used.
    for sub in ("frontend/node_modules", "backend/.venv"):
        if (worktree / sub).is_dir():
            args.append(f"--tmpfs=/work/{sub}:rw,exec,mode=1777")
    if (worktree / ".git").exists():
        args += ["-v", f"{worktree / '.git'}:/work/.git:ro"]
    if workdir == "/work/frontend":
        # Vite bundles the test config next to the image's read-only dependencies.
        args.append("--tmpfs=/node_modules/.vite-temp:rw,mode=1777,size=32m")
    if llm:
        args += [f"--env=HTTPS_PROXY=http://{PROXY}:3128", "--env=NO_PROXY=localhost,127.0.0.1"]
        # Name only: docker copies the value from its own environment, so it is not in argv.
        args += [f"--env={key}" for key in CREDENTIALS if os.environ.get(key)]
    args += [f"--env={k}={v}" for k, v in (env or {}).items()]
    return [*args, f"--workdir={workdir}", IMAGE, *command]


def has_credential() -> bool:
    return any(os.environ.get(key) for key in CREDENTIALS)


def build_image() -> CmdResult:
    with tempfile.TemporaryDirectory() as tmp:
        for rel in (
            "backend/pyproject.toml",
            "backend/uv.lock",
            "backend/.python-version",
            "frontend/package.json",
            "frontend/package-lock.json",
        ):
            target = Path(tmp) / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPO_ROOT / rel, target)
        dockerfile = str(REPO_ROOT / "infra" / "sandbox" / "Dockerfile")
        return docker("build", "-t", IMAGE, "-f", dockerfile, tmp)


def ensure_services() -> None:
    """Internal network, throwaway test database and the egress proxy. Safe to call again."""
    if not docker("network", "inspect", NETWORK).ok:
        _must(docker("network", "create", "--internal", NETWORK))
    if not docker("inspect", DATABASE).ok:
        _must(
            docker(
                "run",
                "-d",
                f"--name={DATABASE}",
                f"--network={NETWORK}",
                "-e",
                "POSTGRES_USER=turaq",
                "-e",
                "POSTGRES_PASSWORD=turaq-local",
                "-e",
                "POSTGRES_DB=turaq_test",
                PG_IMAGE,
            )
        )
    _must(docker("start", DATABASE))
    if not docker("inspect", PROXY).ok:
        script = REPO_ROOT / "infra" / "sandbox" / "proxy.py"
        _must(
            docker(
                "create",
                f"--name={PROXY}",
                "--read-only",
                "--cap-drop=ALL",
                "--user=1000:1000",
                "-v",
                f"{script}:/proxy.py:ro",
                "python:3.12-slim",
                "python",
                "-u",
                "/proxy.py",
            )
        )
        _must(docker("network", "connect", NETWORK, PROXY))  # second leg, inside
    _must(docker("start", PROXY))
    for _ in range(60):
        if docker("exec", DATABASE, "pg_isready", "-h", "127.0.0.1", "-U", "turaq").ok:
            return
        time.sleep(1)
    raise RuntimeError("sandbox database did not become ready")


def _must(result: CmdResult) -> None:
    if not result.ok:
        raise RuntimeError(f"sandbox setup failed: {result.out[-500:]}")


def snapshot(repo_root: Path, into: Path) -> Path:
    """Tracked files only, for nodes that run before a worktree exists. No `.env`, no `.git`."""
    archive = into / "head.tar"
    target = into / "tree"
    target.mkdir()
    subprocess.run(
        ["git", "archive", "--format=tar", "-o", str(archive), "HEAD"], cwd=repo_root, check=True
    )
    shutil.unpack_archive(archive, target, filter="data")
    return target


class SandboxedClaudeDriver(ClaudeCliDriver):
    """`claude -p` inside the sandbox. The host login is not mounted: a credential must be in
    CLAUDE_CODE_OAUTH_TOKEN (from `claude setup-token`) or ANTHROPIC_API_KEY."""

    def call(
        self, node: str, prompt: str, cwd: Path, max_turns: int, max_budget_usd: float
    ) -> LLMResult:
        if not has_credential():
            return LLMResult(ok=False, text="", error=f"no credential: set {CREDENTIALS[0]}")
        ensure_services()
        argv = self.argv(node, max_turns, max_budget_usd)
        with tempfile.TemporaryDirectory() as tmp:
            tree = cwd
            if cwd.resolve() == REPO_ROOT:  # never mount the main checkout
                tree = snapshot(cwd, Path(tmp))
            res = docker(
                *run_args(tree, argv, llm=True, env=DATABASE_ENV),
                timeout=self.timeout_s,
                stdin=prompt,
            )
        # The CLI prints one JSON object; docker may print warnings around it.
        start = res.out.find('{"')
        if start < 0:
            return LLMResult(ok=False, text="", error=f"exit {res.code}: {res.out[-500:]}")
        return parse_claude_json(res.out[start : res.out.rfind("}") + 1])


@dataclass
class SandboxQA:
    """The QA gate with no proxy and no credential. The contract drift check runs on the host
    afterwards, because git inside the container has no repository."""

    def run(self, worktree: Path) -> QAReport:
        ensure_services()
        steps: list[dict[str, object]] = []
        for name, command in (
            ("backend", SANDBOX_BACKEND_CMD),
            ("frontend", SANDBOX_FRONTEND_CMD),
        ):
            if not (worktree / name).is_dir():
                steps.append({"name": name, "ok": True, "skipped": f"no {name}/"})
                continue
            started = time.monotonic()
            res = docker(
                *run_args(
                    worktree,
                    ["bash", "-c", command],
                    workdir=f"/work/{name}",
                    env=DATABASE_ENV,
                )
            )
            steps.append(
                {
                    "name": name,
                    "cmd": f"[sandbox] cd {name} && {command}",
                    "ok": res.ok,
                    "seconds": round(time.monotonic() - started, 1),
                    "tail": res.out[-3000:],
                }
            )
        steps.append(contract_drift(worktree))
        passed = all(bool(s["ok"]) for s in steps)
        summary = next(
            (
                line.strip("= ")
                for line in reversed(str(steps[0].get("tail", "")).splitlines())
                if " passed" in line or " failed" in line
            ),
            "no test summary",
        )
        return QAReport(passed=passed, summary=summary, steps=steps)


def contract_drift(worktree: Path) -> dict[str, object]:
    res = subprocess.run(
        ["git", "diff", "--exit-code", "--ignore-space-at-eol", "--", "docs/specs/openapi.yaml"],
        cwd=worktree,
        env=child_env(),
        capture_output=True,
        check=False,
    )
    return {"name": "contract-drift", "ok": res.returncode == 0}


CHECK_SCRIPT = """
import json, os, pathlib, socket
def attempt(fn):
    try:
        return "allowed: " + str(fn())
    except Exception as exc:
        return "blocked: " + type(exc).__name__
def proxy(target):
    s = socket.create_connection(("turaq-sbx-proxy", 3128), 10)
    s.sendall(("CONNECT " + target + " HTTP/1.1" + chr(13) + chr(10)) .encode() + bytes([13, 10]))
    return s.recv(64).decode().splitlines()[0]
status = pathlib.Path("/proc/self/status").read_text().splitlines()
markers = ("TOKEN", "SECRET", "KEY", "PASSWORD")
print(json.dumps({
    "uid": os.getuid(),
    "effective_capabilities": [l.split()[1] for l in status if l.startswith("CapEff")][0],
    "read_host_canary": attempt(lambda: pathlib.Path(os.environ["CANARY"]).read_text()),
    "write_outside_worktree": attempt(lambda: pathlib.Path("/etc/x").write_text("x")),
    "write_git_pointer": attempt(lambda: pathlib.Path("/work/.git").write_text("x")),
    "direct_egress": attempt(lambda: socket.create_connection(("1.1.1.1", 443), 5).getpeername()),
    "proxy_reply_for_other_host": attempt(lambda: proxy("example.com:443")),
    "proxy_reply_for_anthropic": attempt(lambda: proxy("api.anthropic.com:443")),
    "secret_like_env": sorted(k for k in os.environ if any(m in k.upper() for m in markers)),
}))
"""


def check(out: Path) -> dict[str, object]:
    """Run the escape attempts for real and save what happened."""
    ensure_services()
    # A fake host secret: it must not show up inside.
    os.environ.setdefault("TURAQ_SANDBOX_CANARY_SECRET", "do-not-leak")
    with tempfile.TemporaryDirectory() as tmp:
        canary = Path(tmp) / "host-canary.txt"
        canary.write_text("host-only", encoding="utf-8")
        tree = Path(tmp) / "tree"
        tree.mkdir()
        (tree / ".git").write_text("gitdir: nowhere", encoding="utf-8")
        res = docker(
            *run_args(tree, ["/opt/venv/bin/python", "-"], env={"CANARY": canary.as_posix()}),
            stdin=CHECK_SCRIPT,
        )
    _must(res)
    report: dict[str, object] = json.loads(res.out[res.out.index("{") :])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report
