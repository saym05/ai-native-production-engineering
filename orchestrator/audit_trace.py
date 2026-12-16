"""Allow-list the operational fields that may leave a private checkpoint."""

from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from orchestrator.state import RunState


def metrics(data: dict[str, Any], driver: str) -> dict[str, Any]:
    model = data.get("model")
    return {
        "model": model
        if isinstance(model, str)
        and re.fullmatch(r"(gpt|o[1-9]|claude|codex)[a-zA-Z0-9.-]{0,63}", model)
        else None,
        "duration_ms": data.get("duration_ms"),
        "turns": data.get("num_turns"),
        "api_estimate_usd": data.get("total_cost_usd") or None if driver == "real" else None,
        "usage": {
            key: data.get("usage", {}).get(key)
            for key in (
                "input_tokens",
                "output_tokens",
                "cache_read_input_tokens",
                "cache_creation_input_tokens",
            )
        },
    }


def export(folder: Path, state: RunState) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    identifier = hashlib.sha256(state.run_id.encode()).hexdigest()[:24]
    target = folder / (identifier + ".json")
    keys = ("node", "outcome", "attempt", "started_at", "ended_at", "duration_s", "committed")
    stages = []
    for stage in state.stages:
        row = {key: stage[key] for key in keys if key in stage}
        for name, source in (("regression", stage.get("regression", {})), ("agent", stage)):
            if "llm" in source:
                row[name] = metrics(source["llm"], state.driver)
        if "qa" in stage:
            row["checks"] = [
                {"name": s["name"], "ok": s["ok"], "seconds": s.get("seconds")}
                for s in stage["qa"]["steps"]
            ]
            row["security_ok"] = stage["security"]["ok"]
        if "evidence" in stage:
            row["evidence"] = {
                k: v
                for k, v in stage["evidence"].items()
                if k in ("ok", "passed", "sha256", "simulated", "skills")
            }
        stages.append(row)
    safe = {
        "id": identifier,
        "issue": state.issue.get("number"),
        "status": state.status,
        "driver": state.driver,
        "tokens": state.tokens,
        "budgets": state.budgets,
        "retries": state.retries,
        "created_at": state.created_at,
        "updated_at": state.updated_at,
        "stages": stages,
        "transitions": state.transitions,
        "actual_usd": None,
        "pr": state.result.get("pr", {}).get("number"),
        "regression_sha256": state.artifacts.get("regression"),
    }
    tmp = target.with_suffix(".tmp")
    tmp.write_text(json.dumps(safe, indent=2) + "\n", encoding="utf8")
    os.replace(tmp, target)
