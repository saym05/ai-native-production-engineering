"""LLM drivers. The real one shells out to headless Claude Code; the fake one is scripted."""

from __future__ import annotations

import json
import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from orchestrator.config import ALLOWED_TOOLS, child_env


@dataclass
class LLMResult:
    ok: bool
    text: str
    total_cost_usd: float = 0.0
    usage: dict[str, int] = field(default_factory=dict)
    num_turns: int = 0
    duration_ms: int = 0
    error: str = ""
    raw_meta: dict[str, Any] = field(default_factory=dict)

    def metrics(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "total_cost_usd": self.total_cost_usd,
            "usage": self.usage,
            "num_turns": self.num_turns,
            "duration_ms": self.duration_ms,
            "error": self.error,
            **self.raw_meta,
        }


class LLMDriver(Protocol):
    name: str

    def call(
        self, node: str, prompt: str, cwd: Path, max_turns: int, max_budget_usd: float
    ) -> LLMResult: ...


USAGE_KEYS = (
    "input_tokens",
    "output_tokens",
    "cache_read_input_tokens",
    "cache_creation_input_tokens",
)


def parse_claude_json(stdout: str) -> LLMResult:
    """Parse `claude -p --output-format json`.

    Success is decided by `is_error`, never by `subtype`: the CLI reports
    `subtype: "success"` together with `is_error: true` on authentication failures.
    """
    try:
        data = json.loads(stdout)
    except json.JSONDecodeError:
        return LLMResult(ok=False, text="", error=f"non-JSON output: {stdout[:500]}")
    if not isinstance(data, dict):
        return LLMResult(ok=False, text="", error="unexpected JSON shape")
    usage_raw = data.get("usage") or {}
    usage = {k: int(usage_raw.get(k, 0) or 0) for k in USAGE_KEYS}
    is_error = bool(data.get("is_error", True))
    text = str(data.get("result", ""))
    return LLMResult(
        ok=not is_error,
        text=text,
        total_cost_usd=float(data.get("total_cost_usd", 0.0) or 0.0),
        usage=usage,
        num_turns=int(data.get("num_turns", 0) or 0),
        duration_ms=int(data.get("duration_ms", 0) or 0),
        error=text if is_error else "",
        raw_meta={
            "model": data.get("model"),
            "session_id": data.get("session_id", ""),
            "subtype": data.get("subtype", ""),
            "terminal_reason": data.get("terminal_reason", ""),
        },
    )


class ClaudeCliDriver:
    name = "claude"

    def __init__(self, binary: str = "claude", timeout_s: int = 1800) -> None:
        self.binary = binary
        self.timeout_s = timeout_s

    def argv(self, node: str, max_turns: int, max_budget_usd: float) -> list[str]:
        argv = [
            self.binary,
            "-p",
            "--output-format",
            "json",
            "--max-turns",
            str(max_turns),
            "--max-budget-usd",
            f"{max_budget_usd:.2f}",
            "--no-session-persistence",
            "--allowedTools",
            *ALLOWED_TOOLS[node],
        ]
        if node in ("pm", "dev"):
            argv += ["--permission-mode", "acceptEdits"]
        return argv

    def call(
        self, node: str, prompt: str, cwd: Path, max_turns: int, max_budget_usd: float
    ) -> LLMResult:
        try:
            proc = subprocess.run(
                self.argv(node, max_turns, max_budget_usd),
                input=prompt,
                cwd=cwd,
                env=child_env(),
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=self.timeout_s,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            return LLMResult(ok=False, text="", error=f"{type(exc).__name__}: {exc}")
        if not proc.stdout.strip():
            return LLMResult(
                ok=False, text="", error=f"exit {proc.returncode}: {proc.stderr.strip()[:500]}"
            )
        return parse_claude_json(proc.stdout)


Script = Callable[[str, str, int], LLMResult]


class FakeDriver:
    """Scripted driver for tests and dry runs. `script(node, prompt, call_index)`."""

    name = "fake"

    def __init__(self, script: Script | None = None, cost_per_call: float = 0.01) -> None:
        self.script = script
        self.cost_per_call = cost_per_call
        self.calls: list[tuple[str, int, float]] = []

    def call(
        self, node: str, prompt: str, cwd: Path, max_turns: int, max_budget_usd: float
    ) -> LLMResult:
        self.calls.append((node, max_turns, max_budget_usd))
        if self.script is not None:
            return self.script(node, prompt, len(self.calls))
        return default_fake(node, self.cost_per_call)


def default_fake(node: str, cost: float) -> LLMResult:
    text = {
        "intake": json.dumps({"decision": "approve", "reason": "in scope", "questions": []}),
        "pm": "Spec updated.",
        "eng_review": "Plan: add route, schema, test.",
        "dev": "Implemented.",
    }[node]
    return LLMResult(
        ok=True,
        text=text,
        total_cost_usd=cost,
        usage={"input_tokens": 100, "output_tokens": 50},
        num_turns=1,
        duration_ms=10,
    )


def extract_json_object(text: str) -> dict[str, Any] | None:
    """Return the last JSON object in a model reply (models sometimes add prose around it)."""
    fenced = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.S)
    candidates = fenced or re.findall(r"\{.*\}", text, flags=re.S)
    for raw in reversed(candidates):
        try:
            value = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            return value
    return None
