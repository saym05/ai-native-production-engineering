"""Reproduce the feature ledger offline from reviewed PR extracts and local traces."""

import json
from decimal import Decimal
from pathlib import Path
import re
from statistics import mean

BASE = Path(__file__).resolve().parents[2] / "docs/agents"


def trace(data):
    totals = data["totals"]
    steps = data["stages"]
    models = {s["llm"]["model"] for s in steps if s.get("llm", {}).get("model")}
    failed = [
        s["outcome"]
        for s in steps
        if s.get("outcome")
        in {
            "driver_error",
            "budget_exhausted",
            "fail_retry",
            "retries_exhausted",
            "deploy_error",
        }
    ]
    measured = any(s.get("llm", {}).get("usage") for s in steps)
    return dict(
        run_id=data["run_id"],
        issue=data["issue"]["number"],
        pr=None,
        input=totals.get("input_tokens") if measured else None,
        cached=totals.get("cache_read_input_tokens") if measured else None,
        output=totals.get("output_tokens") if measured else None,
        retries=data["retries"],
        stage_seconds=[s["duration_s"] for s in steps if "duration_s" in s],
        failures=", ".join(failed) or "none recorded",
        driver=data["driver"],
        outcome=data["status"],
        model=", ".join(sorted(models)) or None,
        actual_usd=None,
        estimate_usd=totals.get("cost_usd")
        if data["driver"] == "real" and measured and totals.get("cost_usd")
        else None,
    )


def records(base):
    reviewed = json.loads((base / "usage.json").read_text())
    runs = {row["run_id"]: row for row in reviewed}
    for path in sorted((base / "runs").glob("*.json")):
        data = json.loads(path.read_text())
        if data.get("driver") not in ("codex", "real") or not data.get("issue", {}).get(
            "number"
        ):
            continue
        runs.setdefault(data["run_id"], trace(data))
    return list(runs.values())


def cost(rows):
    # Never substitute the driver's token price estimate for a billed amount.
    if not rows or any(r.get("actual_usd") is None for r in rows):
        return None
    return sum(Decimal(str(r["actual_usd"])) for r in rows)


def show(value):
    return "n/a" if value is None else str(value)


def report(rows):
    shipped = {r["issue"] for r in rows if r.get("pr") and r["outcome"] == "merged"}
    costs = {issue: cost([r for r in rows if r["issue"] == issue]) for issue in shipped}
    average = mean(costs.values()) if shipped and None not in costs.values() else None
    merged = [r for r in rows if r.get("pr") and r["outcome"] == "merged"]
    failed = sum(r["outcome"] in ("escalated", "rejected") for r in rows)
    lines = [
        "# Agent usage by feature",
        "",
        "Rebuild with `python3 scripts/ci/finops.py` from the repository root.",
        "The reviewed extracts in usage.json come from the linked PR descriptions. Local real traces are deduplicated by run ID. Each shipped feature is counted once by Issue. Recorded stage times exclude unreported stages and pauses between invocations.",
        "",
        f"Shipped features **{len(shipped)}**. Average billed USD per feature **{show(average)}**.",
        f"Escalated or rejected runs **{failed}/{len(rows)}**. Retries **{sum(r['retries'] for r in rows)}**.",
        "",
        "| Issue | Source | Driver / model | Input | Cached | Output | Recorded s | Retries | Outcome | Failures | API estimate USD | Billed USD |",
        "|---|---|---|---:|---:|---:|---:|---:|---|---|---:|---:|",
    ]
    for r in rows:
        if not all(
            re.fullmatch(r"[a-zA-Z0-9_,. /:-]+", str(r[k]))
            for k in ("driver", "model", "outcome", "run_id")
        ):
            raise ValueError("unsafe trace metadata")
        source = (
            f"[PR {int(r['pr'])}](https://github.com/saym05/ai-native-production-engineering/pull/{int(r['pr'])})"
            if r["pr"]
            else f"[trace](runs/{r['run_id']}.json)"
        )
        duration = round(sum(r["stage_seconds"]), 3) if r["stage_seconds"] else None
        values = [
            int(r["issue"]),
            source,
            r["driver"] + " / " + show(r["model"]),
            r["input"],
            r["cached"],
            r["output"],
            duration,
            r["retries"],
            r["outcome"],
            r["failures"],
            r.get("estimate_usd"),
            r.get("actual_usd"),
        ]
        lines.append("| " + " | ".join(map(show, values)) + " |")
    lines += ["", "## Shipped totals", ""]
    for k in ("input", "cached", "output"):
        known = [r[k] for r in merged if r[k] is not None]
        lines.append(
            f"- {k.title()} tokens {show(sum(known) if known else None)} ({len(known)}/{len(merged)} records)"
        )
    lines += ["", "## Attributable billed USD by feature", ""]
    lines.extend(f"- Issue #{i} — {show(costs[i])}" for i in sorted(shipped))
    lines += [
        "",
        "Cached input is included in Codex input. ChatGPT subscription runs have no attributable dollar cost in these records. Model identifiers were not reported in the historical PRs. Only enter actual_usd from a reconciled per-run charge. An incomplete feature or portfolio has no billed average. API estimates never enter that calculation.",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    (BASE / "FINOPS.md").write_text(report(records(BASE)), encoding="utf-8")
