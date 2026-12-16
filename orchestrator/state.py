"""Durable run state. Written to docs/agents/runs/<run_id>.json after every transition."""

from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from orchestrator.config import Budgets

TERMINAL = {
    "quota_paused",
    "rejected",
    "awaiting_user",
    "escalated",
    "awaiting_human_approval",
    "approved_for_prod",
    "promoted_to_prod",
}


def utcnow() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def slugify(text: str, limit: int = 40) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return (slug[:limit].rstrip("-")) or "task"


@dataclass
class Totals:
    cost_usd: float = 0.0
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_input_tokens: int = 0
    cache_creation_input_tokens: int = 0
    num_turns: int = 0
    llm_duration_ms: int = 0

    def add(self, llm: dict[str, Any]) -> None:
        self.cost_usd = round(self.cost_usd + float(llm.get("total_cost_usd", 0.0)), 6)
        usage = llm.get("usage", {})
        self.input_tokens += int(usage.get("input_tokens", 0))
        self.output_tokens += int(usage.get("output_tokens", 0))
        self.cache_read_input_tokens += int(usage.get("cache_read_input_tokens", 0))
        self.cache_creation_input_tokens += int(usage.get("cache_creation_input_tokens", 0))
        self.num_turns += int(llm.get("num_turns", 0))
        self.llm_duration_ms += int(llm.get("duration_ms", 0))


@dataclass
class RunState:
    run_id: str
    request: dict[str, Any]  # title, body, source ("cli" | "phone"), labels
    budgets: dict[str, Any]
    driver: str
    status: str = "running"
    current_node: str = "intake"
    issue: dict[str, Any] = field(default_factory=dict)  # number, url
    branch: str = ""
    worktree: str = ""
    retries: int = 0
    created_at: str = field(default_factory=utcnow)
    updated_at: str = field(default_factory=utcnow)
    totals: Totals = field(default_factory=Totals)
    stages: list[dict[str, Any]] = field(default_factory=list)
    transitions: list[dict[str, Any]] = field(default_factory=list)
    artifacts: dict[str, Any] = field(default_factory=dict)
    result: dict[str, Any] = field(default_factory=dict)

    @property
    def budget(self) -> Budgets:
        return Budgets.from_dict(self.budgets)

    @property
    def tokens(self) -> int:
        total = self.totals.input_tokens + self.totals.output_tokens
        if self.driver == "real":
            total += self.totals.cache_read_input_tokens + self.totals.cache_creation_input_tokens
        return total

    @property
    def remaining_usd(self) -> float:
        return round(self.budget.max_total_usd - self.totals.cost_usd, 6)

    @property
    def done(self) -> bool:
        return self.status in TERMINAL

    @property
    def cost_label(self) -> str:
        if self.driver == "codex":
            return "ChatGPT subscription (USD unavailable)"
        return f"${self.totals.cost_usd:.4f}"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RunState:
        data = dict(data)
        data["totals"] = Totals(**data.get("totals", {}))
        return cls(**data)


class RunStore:
    """One JSON file per run. Atomic replace so a crash never leaves a half-written file."""

    def __init__(self, runs_dir: Path) -> None:
        self.runs_dir = runs_dir

    def path(self, run_id: str) -> Path:
        return self.runs_dir / f"{run_id}.json"

    def save(self, state: RunState) -> Path:
        state.updated_at = utcnow()
        self.runs_dir.mkdir(parents=True, exist_ok=True)
        target = self.path(state.run_id)
        tmp = target.with_suffix(".json.tmp")
        text = json.dumps(state.to_dict(), indent=2, ensure_ascii=False) + "\n"
        with tmp.open("w", encoding="utf-8", newline="\n") as stream:
            os.chmod(tmp, 0o600)
            stream.write(text)
        os.replace(tmp, target)
        from orchestrator.audit_trace import export

        export(self.runs_dir / "traces", state)
        return target

    def load(self, run_id: str) -> RunState:
        data = json.loads(self.path(run_id).read_text(encoding="utf-8"))
        return RunState.from_dict(data)
