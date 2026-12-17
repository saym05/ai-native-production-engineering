"""Independent, deterministic release checks. All application data is disposable."""

import hashlib
import re
import secrets
import subprocess
from pathlib import Path
from typing import Any

from orchestrator import sandbox
from orchestrator.compose_preview import ComposePreview
from orchestrator.config import REPO_ROOT, qa_env
from orchestrator.deploy import DeployError

SUITES = ("security", "concurrency", "costs", "api", "funnel", "open_findings", "mail_templates")


def pytest_gate(tree: Path, files: list[str]) -> tuple[bool, bool, int]:
    """Distinguish assertion failures from infrastructure errors or empty collection."""
    args = sandbox.run_args(
        tree,
        ["pytest", "-q", "--tb=short", "-p", "no:cacheprovider", *files],
        workdir="/work/backend",
        env=sandbox.DATABASE_ENV,
    )
    res = sandbox.docker(*args, timeout=600)
    passed = re.search(r"(\d+) passed", res.out)
    failed = (
        res.code == 1
        and "FAILED " in res.out
        and bool(re.search(r"(?m)^E\s+(?:assert |AssertionError)", res.out))
        and "ERROR " not in res.out
    )
    count = int(passed[1]) if passed else 0
    return res.ok and count > 0, failed, count


def red_team(tree: Path, simulate: bool) -> dict[str, Any]:
    """Check existing access controls, contention, limits and cost invariants offline."""
    if simulate:
        return {"ok": True, "simulated": True}
    files = [f"tests/test_{name}.py" for name in SUITES]
    if not all((tree / "backend" / file).is_file() for file in files):
        return {"ok": False}
    passed, _, count = pytest_gate(tree, files)
    checks = {}
    for name, command in (
        (
            "cost",
            ["python", ".agents/skills/turaq-cost-invariants/check_invariants.py", "--skip-tests"],
        ),
        (
            "self_test",
            ["python", ".agents/skills/turaq-cost-invariants/check_invariants.py", "--self-test"],
        ),
        ("contract", ["python", ".agents/skills/openapi-drift-auditor/audit_drift.py"]),
    ):
        args = sandbox.run_args(
            tree, command, env={**sandbox.DATABASE_ENV, "npm_config_offline": "true"}
        )
        checks[name] = sandbox.docker(*args, timeout=180).ok
    return {
        "ok": passed and all(checks.values()),
        "passed": count,
        "suites": list(SUITES),
        "skills": checks,
    }


def browser(tree: Path, simulate: bool) -> dict[str, Any]:
    if simulate:
        return {"ok": True, "simulated": True}
    tag = "qa" + secrets.token_hex(10)
    preview = ComposePreview(tag)
    evidence = REPO_ROOT / ".orchestrator" / "evidence"
    evidence.mkdir(parents=True, exist_ok=True, mode=0o700)
    shot = evidence / f"{tag}.png"
    started = False
    try:
        url = preview.start(tree)["url"]
        started = True
        proc = subprocess.run(
            ["node", str(REPO_ROOT / "orchestrator/browser.cjs"), url, str(shot)],
            env=qa_env(),
            capture_output=True,
            timeout=120,
            check=False,
        )
        if proc.returncode or not shot.is_file():
            return {"ok": False}
        return {
            "ok": True,
            "file": shot.name,
            "sha256": hashlib.sha256(shot.read_bytes()).hexdigest(),
        }
    except (DeployError, OSError, subprocess.TimeoutExpired):
        return {"ok": False}
    finally:
        if started:
            preview.docker(*preview.compose, "down", "--volumes")
            preview.docker("image", "rm", f"turaq-dev-api:{tag}", f"turaq-dev-web:{tag}")


def regression_path(tree: Path, issue: int) -> Path:
    return tree / "backend" / "tests" / f"test_regression_{issue}.py"


def regression(tree: Path, issue: int, expected: str = "") -> str:
    """Only a new test can enter the red phase. Run the identical file again for green."""
    tree = tree.resolve()
    path = regression_path(tree, issue)
    if not path.is_file() or path.resolve() != path.absolute():
        return ""
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if not expected:
        status = subprocess.check_output(
            ["git", "status", "--porcelain", "-uall"], cwd=tree, env=qa_env(), text=True
        )
        if status.splitlines() != ["?? " + path.relative_to(tree).as_posix()]:
            return ""
    elif digest != expected:
        return ""
    passed, failed, _ = pytest_gate(tree, ["tests/" + path.name])
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        return ""
    return digest if (passed if expected else failed) else ""
