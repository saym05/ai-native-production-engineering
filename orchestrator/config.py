"""Hard budgets and repository settings for one orchestrator run.

Every number here is a ceiling the runner enforces, not a hint for the model.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
GITHUB_REPO = "saym05/ai-native-production-engineering"
BASE_BRANCH = "feat/13-backend"
RUNS_DIR = REPO_ROOT / "docs" / "agents" / "runs"
WORKTREES_DIR = REPO_ROOT / ".orchestrator" / "worktrees"

LLM_NODES = ("intake", "pm", "eng_review", "dev")


@dataclass(frozen=True)
class NodeBudget:
    max_turns: int
    max_usd: float


@dataclass(frozen=True)
class Budgets:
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
            max_retries=int(data["max_retries"]),
            max_total_usd=float(data["max_total_usd"]),
            nodes=nodes,
        )


# Tools each LLM node may use in headless mode. Nothing can push, merge or call gh:
# side effects on GitHub belong to the deterministic runner, not to the model.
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
        "Bash(uv run:*)",
        "Bash(uv sync:*)",
        "Bash(cd backend && uv run:*)",
        "Bash(git status:*)",
        "Bash(git diff:*)",
    ],
}

QA_BACKEND_CMD = "uv run ruff check . && uv run mypy app && uv run pytest -q"
