"""Command line: python -m orchestrator {run,resume,answer,approve,status,mermaid}."""

from __future__ import annotations

import argparse
import io
import json
import os
import shutil
import sys
import tempfile
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

from orchestrator.codex_driver import CodexDriver, signed_in
from orchestrator.compose_preview import ComposeDeployer
from orchestrator.config import (
    GITHUB_REPO,
    REPO_ROOT,
    RUNS_DIR,
    WORKTREES_DIR,
    Budgets,
    missing_tools,
)
from orchestrator.deploy import Deployer, KindDeployer
from orchestrator.graph import Context, Runner, mermaid
from orchestrator.llm import ClaudeCliDriver, FakeDriver
from orchestrator.sandbox import (
    SandboxedClaudeDriver,
    SandboxQA,
    build_image,
    check,
    ensure_services,
    has_credential,
)
from orchestrator.state import RunState, RunStore, slugify
from orchestrator.tools import (
    FakeGit,
    FakeGitHub,
    FakeQA,
    FakeScanner,
    GhCli,
    GitCli,
    GitleaksScanner,
    ShellQA,
)


def check_provider(driver: str) -> bool:
    if driver not in ("real", "codex"):
        raise SystemExit("Unknown orchestrator driver")
    missing = missing_tools()
    # "none" runs model output on the host with the user's rights: for debugging only.
    sandboxed = os.environ.get("TURAQ_ORCH_SANDBOX", "docker") != "none"
    if driver == "codex":
        if not sandboxed:
            raise SystemExit("Codex requires Docker QA")
        missing = [m for m in missing if m not in ("uv", "claude")]
        if not signed_in():
            missing.append("codex login via ChatGPT")
        if not shutil.which("docker"):
            missing.append("docker")
    elif sandboxed:
        missing = [m for m in missing if m != "claude"]  # claude runs inside the image
        if shutil.which("docker") is None:
            missing.append("docker")
        if not has_credential():
            missing.append("CLAUDE_CODE_OAUTH_TOKEN (from `claude setup-token`)")
    if missing:
        raise SystemExit(f"preflight failed, missing: {', '.join(missing)}")
    return sandboxed


def select_deployer() -> Deployer | None:
    mode = os.environ.get("TURAQ_ORCH_DEPLOY", "kind")
    if mode == "none":
        return None
    if mode == "compose":
        return ComposeDeployer()
    if mode == "kind":
        return KindDeployer()
    raise SystemExit("TURAQ_ORCH_DEPLOY must be kind, compose or none")


def build_context(driver: str, runs_dir: Path | None = None) -> Context:
    if driver == "fake":
        tmp = Path(tempfile.mkdtemp(prefix="turaq-orch-"))
        return Context(
            driver=FakeDriver(),
            github=FakeGitHub(),
            git=FakeGit(),
            qa=FakeQA(),
            scanner=FakeScanner(),
            store=RunStore(runs_dir or tmp / "runs"),
            repo_root=REPO_ROOT,
            worktrees_dir=tmp / "worktrees",
        )
    sandboxed = check_provider(driver)
    if driver == "codex":
        ensure_services()
    return Context(
        driver=CodexDriver()
        if driver == "codex"
        else (SandboxedClaudeDriver() if sandboxed else ClaudeCliDriver()),
        github=GhCli(cwd=REPO_ROOT),
        git=GitCli(REPO_ROOT),
        qa=SandboxQA() if sandboxed else ShellQA(),
        scanner=GitleaksScanner(),
        store=RunStore(runs_dir or RUNS_DIR),
        repo_root=REPO_ROOT,
        worktrees_dir=WORKTREES_DIR,
        deployer=select_deployer(),
    )


def new_state(
    title: str,
    body: str,
    source: str,
    labels: list[str],
    driver: str,
    max_total_usd: float,
    issue: int | None = None,
) -> RunState:
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    budgets = replace(Budgets(), max_total_usd=max_total_usd)
    state = RunState(
        run_id=f"{stamp}-{slugify(title, 30)}",
        request={"title": title, "body": body, "source": source, "labels": labels},
        budgets=budgets.to_dict(),
        driver=driver,
    )
    if issue is not None:
        state.issue = {"number": issue, "url": f"https://github.com/{GITHUB_REPO}/issues/{issue}"}
    return state


def summary(state: RunState) -> dict[str, object]:
    return {
        "run_id": state.run_id,
        "status": state.status,
        "current_node": state.current_node,
        "issue": state.issue.get("url"),
        "pr": state.result.get("pr", {}).get("url"),
        "tests": state.result.get("test_summary"),
        "cost_usd": None if state.driver == "codex" else state.totals.cost_usd,
        "tokens_in_out": [state.totals.input_tokens, state.totals.output_tokens],
        "retries": state.retries,
        "reply": state.result.get("user_reply") or state.result.get("escalation"),
    }


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="orchestrator")
    sub = p.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run", help="start a run (creates a labelled Issue unless --issue)")
    run.add_argument("--title", required=True)
    run.add_argument("--body", default="")
    run.add_argument("--issue", type=int)
    run.add_argument("--labels", default="", help="extra Issue labels, comma separated")
    run.add_argument("--source", choices=["cli", "phone"], default="cli")
    run.add_argument("--max-budget-usd", type=float, default=Budgets().max_total_usd)
    for name in ("run", "resume", "answer", "approve", "status"):
        target = run if name == "run" else sub.add_parser(name)
        if name != "run":
            target.add_argument("run_id")
        target.add_argument("--driver", choices=["real", "fake", "codex"], default="real")
        target.add_argument("--runs-dir", type=Path)
    sub.choices["answer"].add_argument("--text", required=True)
    sub.choices["approve"].add_argument("--by", required=True)
    sub.add_parser("mermaid", help="print the graph generated from EDGES")
    sub.add_parser("sandbox-build", help="build the sandbox image")
    sub.add_parser("sandbox-check", help="run the escape attempts and save the evidence")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.cmd == "mermaid":
        sys.stdout.write(mermaid())
        return 0
    if args.cmd == "sandbox-build":
        built = build_image()
        sys.stdout.write(built.out[-2000:] + "\n")
        return built.code
    if args.cmd == "sandbox-check":
        report = check(REPO_ROOT / "docs" / "security" / "evidence" / "sandbox-check.json")
        sys.stdout.write(json.dumps(report, indent=2) + "\n")
        return 0
    ctx = build_context(args.driver, args.runs_dir)
    runner = Runner(ctx)
    if args.cmd == "run":
        labels = [x.strip() for x in args.labels.split(",") if x.strip()]
        state = new_state(
            args.title,
            args.body,
            args.source,
            labels,
            args.driver,
            args.max_budget_usd,
            args.issue,
        )
        state = runner.run(state)
    else:
        state = ctx.store.load(args.run_id)
        if state.driver != args.driver:
            raise SystemExit("Use the original --driver to resume a run")
        if args.cmd == "resume":
            state = runner.resume(state)
        elif args.cmd == "answer":
            state = runner.answer(state, args.text)
        elif args.cmd == "approve":
            state = runner.approve(state, args.by)
    out = summary(state) | {"run_file": str(ctx.store.path(state.run_id))}
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")  # repo path contains Cyrillic; cp1252 crashed
    sys.stdout.write(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    return 0
