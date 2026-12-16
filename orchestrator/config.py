"""Hard budgets and repository settings for one orchestrator run.

Every number here is a ceiling the runner enforces, not a hint for the model.
"""

from __future__ import annotations

import os
import shutil
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
GITHUB_REPO = "saym05/ai-native-production-engineering"
BASE_BRANCH = os.environ.get("TURAQ_ORCH_BASE_BRANCH", "main")
RUNS_DIR = REPO_ROOT / "docs" / "agents" / "runs"
WORKTREES_DIR = REPO_ROOT / ".orchestrator" / "worktrees"

LLM_NODES = ("intake", "pm", "eng_review", "dev")


@dataclass(frozen=True)
class NodeBudget:
    max_turns: int
    max_usd: float


@dataclass(frozen=True)
class Budgets:
    max_tokens: int = 400_000
    max_iterations: int = 30
    max_retries: int = 2  # QA -> dev loops after the first dev attempt
    max_total_usd: float = 3.00  # whole run, all nodes, all retries
    nodes: dict[str, NodeBudget] = field(
        default_factory=lambda: {
            "intake": NodeBudget(max_turns=3, max_usd=0.15),
            "pm": NodeBudget(max_turns=12, max_usd=0.45),
            "eng_review": NodeBudget(max_turns=8, max_usd=0.30),
            "dev": NodeBudget(max_turns=40, max_usd=1.20),
        }
    )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Budgets:
        nodes = {k: NodeBudget(**v) for k, v in data["nodes"].items()}
        return cls(
            max_tokens=int(data.get("max_tokens", 400_000)),
            max_iterations=int(data.get("max_iterations", 30)),
            max_retries=int(data["max_retries"]),
            max_total_usd=float(data["max_total_usd"]),
            nodes=nodes,
        )


# Tools each LLM node may use in headless mode. No rule permits git push or gh: side effects on
# GitHub belong to the deterministic runner, not to the model. `uv run` is listed per tool because
# a bare `uv run:*` prefix would permit any program. This is not a sandbox: pytest, alembic and the
# QA gate still execute code the model wrote, with the host user's rights.
DEV_UV_COMMANDS = (
    "ruff check",
    "ruff format",
    "mypy",
    "pytest",
    "alembic",
    "python -m scripts.export_openapi",
)
# Bot credentials are for the bot process only, never for the model or the code it wrote.
HOST_ONLY_ENV = ("TURAQ_ORCH_TELEGRAM_TOKEN", "TURAQ_ORCH_STT_API_KEY")


def child_env() -> dict[str, str]:
    return {k: v for k, v in os.environ.items() if k.upper() not in HOST_ONLY_ENV}


SECRET_MARKERS = ("TOKEN", "SECRET", "KEY", "PASSWORD", "CREDENTIAL")
DAILY_MAX_USD = float(os.environ.get("TURAQ_ORCH_DAILY_MAX_USD", "10"))


def qa_env() -> dict[str, str]:
    """For the QA gate, which executes model-written code. Hides secrets held in environment
    variables and the gh login; it does not isolate the filesystem or a system keyring."""
    env = {k: v for k, v in child_env().items() if not any(m in k.upper() for m in SECRET_MARKERS)}
    env["GH_CONFIG_DIR"] = os.devnull
    return env


ALLOWED_TOOLS: dict[str, list[str]] = {
    "intake": ["Read", "Glob", "Grep"],
    "pm": ["Read", "Glob", "Grep", "Edit", "Write"],
    "eng_review": ["Read", "Glob", "Grep"],
    "dev": [
        "Read",
        "Glob",
        "Grep",
        "Edit",
        "Write",
        *[f"Bash(uv run {cmd}:*)" for cmd in DEV_UV_COMMANDS],
        *[f"Bash(cd backend && uv run {cmd}:*)" for cmd in DEV_UV_COMMANDS],
        "Bash(uv sync:*)",
        "Bash(git status:*)",
        "Bash(git diff:*)",
    ],
}

QA_BACKEND_CMD = (
    'test -n "$TURAQ_TEST_DATABASE_URL" && '
    'test "${TURAQ_DATABASE_URL:-$TURAQ_TEST_DATABASE_URL}" = "$TURAQ_TEST_DATABASE_URL" && '
    'export TURAQ_DATABASE_URL="$TURAQ_TEST_DATABASE_URL" && '
    "uv run ruff check . && uv run mypy app && uv run pytest -q"
    " && uv run alembic upgrade head && uv run alembic check"
    " && uv run python -m scripts.export_openapi"
    " && git diff --exit-code -- ../docs/specs/openapi.yaml"
)


def gitleaks_binary() -> str:
    return os.environ.get("TURAQ_ORCH_GITLEAKS") or shutil.which("gitleaks") or "gitleaks"


def missing_tools() -> list[str]:
    """Preflight for real runs: fail before creating an Issue, not halfway through QA."""
    wanted = {"git": "git", "gh": "gh", "uv": "uv", "claude": "claude"}
    missing = [name for name, binary in wanted.items() if shutil.which(binary) is None]
    leaks = gitleaks_binary()
    if shutil.which(leaks) is None and not os.path.isfile(leaks):
        missing.append("gitleaks (set TURAQ_ORCH_GITLEAKS to its path)")
    return missing
