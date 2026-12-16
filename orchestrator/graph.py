"""Deterministic state-graph runner (requirements 2.3).

Every node returns an outcome string; the next node is looked up in EDGES. Nothing else
decides control flow. The mermaid diagram in docs/agents/ORCHESTRATOR.md is generated from
EDGES (`python -m orchestrator mermaid`) and a test asserts the two match.
"""

from __future__ import annotations

import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from orchestrator import gates, prompts
from orchestrator.config import BASE_BRANCH, QA_BACKEND_CMD
from orchestrator.deploy import Deployer, DeployError
from orchestrator.llm import FakeDriver, LLMDriver, LLMResult, extract_json_object
from orchestrator.state import RunState, RunStore, slugify, utcnow
from orchestrator.tools import CO_AUTHOR, Git, GitHub, QARunner, SecurityScanner


@dataclass(frozen=True)
class Edge:
    src: str
    outcome: str
    dst: str
    label: str


ERR = "driver error"
BUDGET = "budget exhausted"

EDGES: tuple[Edge, ...] = (
    Edge("intake", "approved", "pm", "approved"),
    Edge("intake", "clarify", "user_reply", "clarify"),
    Edge("intake", "rejected", "user_reply", "rejected"),
    Edge("intake", "driver_error", "escalate", ERR),
    Edge("intake", "budget_exhausted", "escalate", BUDGET),
    Edge("user_reply", "user_answered", "intake", "user answered"),
    Edge("pm", "ok", "eng_review", "spec committed"),
    Edge("pm", "driver_error", "escalate", ERR),
    Edge("pm", "budget_exhausted", "escalate", BUDGET),
    Edge("eng_review", "ok", "dev", "plan"),
    Edge("eng_review", "driver_error", "escalate", ERR),
    Edge("eng_review", "budget_exhausted", "escalate", BUDGET),
    Edge("dev", "ok", "qa", "committed"),
    Edge("dev", "driver_error", "escalate", ERR),
    Edge("dev", "budget_exhausted", "escalate", BUDGET),
    Edge("qa", "fail_retry", "dev", "fail and retries left"),
    Edge("qa", "retries_exhausted", "escalate", "retries exhausted"),
    Edge("qa", "budget_exhausted", "escalate", BUDGET),
    Edge("qa", "pass", "red_team", "tests and scan pass"),
    Edge("red_team", "pass", "browser", "defensive checks pass"),
    Edge("red_team", "blocked", "escalate", "regression or security failure"),
    Edge("browser", "pass", "deploy_dev", "Chromium verified"),
    Edge("browser", "blocked", "escalate", "missing browser evidence"),
    Edge("deploy_dev", "pr_opened", "human_gate", "PR opened"),
    Edge("deploy_dev", "deploy_error", "escalate", "push, PR or DEV rollout failed"),
    Edge("human_gate", "human_approved", "deploy_prod", "human approval"),
)

TITLES = {
    "intake": "1. Intake and Necessity Validator",
    "user_reply": "Ask or push back",
    "pm": "2. PM and Spec agent",
    "eng_review": "3. Eng review",
    "dev": "4. Dev agent, isolated worktree",
    "qa": "5. QA and security",
    "red_team": "5a. Adversarial QA agent",
    "browser": "5b. Browser E2E",
    "escalate": "Escalate to human",
    "deploy_dev": "6. Deploy to DEV and open PR with evidence",
    "human_gate": "Human approval gate",
    "deploy_prod": "7. Promote the DEV image to PROD",
}

# Nodes after which the runner stops; each sets a terminal status.
PAUSE_NODES = {"user_reply", "escalate", "human_gate", "deploy_prod"}


def route(src: str, outcome: str) -> str:
    for edge in EDGES:
        if edge.src == src and edge.outcome == outcome:
            return edge.dst
    raise KeyError(f"no edge from {src!r} on outcome {outcome!r}")


def mermaid() -> str:
    """Render EDGES; parallel edges between the same pair share one arrow."""
    merged: dict[tuple[str, str], list[str]] = {}
    for edge in EDGES:
        labels = merged.setdefault((edge.src, edge.dst), [])
        if edge.label not in labels:
            labels.append(edge.label)
    used = {n for pair in merged for n in pair}
    lines = ["flowchart LR"]
    lines += [f'    {n}["{TITLES[n]}"]' for n in TITLES if n in used]
    for (src, dst), labels in merged.items():
        lines.append(f"    {src} -->|{' / '.join(labels)}| {dst}")
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------ runner


@dataclass
class Context:
    driver: LLMDriver
    github: GitHub
    git: Git
    qa: QARunner
    scanner: SecurityScanner
    store: RunStore
    repo_root: Path
    worktrees_dir: Path
    deployer: Deployer | None = None  # None: push and PR only


NodeFn = Callable[[Context, RunState, dict[str, Any]], str]


def _llm(ctx: Context, state: RunState, stage: dict[str, Any], node: str, prompt: str) -> str:
    """Call the driver under the node cap and the remaining run budget. Returns an outcome
    ('ok', 'driver_error' or 'budget_exhausted') and records metrics on the stage."""
    budget = state.budget.nodes[node]
    remaining = state.remaining_usd
    if state.tokens >= state.budget.max_tokens:
        return "budget_exhausted"
    if remaining < 0.01:
        stage["detail"] = f"remaining ${remaining:.4f} < $0.01"
        return "budget_exhausted"
    cap = round(min(budget.max_usd, remaining), 2)
    cwd = Path(state.worktree) if state.worktree else ctx.repo_root
    result: LLMResult = ctx.driver.call(node, prompt, cwd, budget.max_turns, cap)
    stage["llm"] = result.metrics() | {"max_turns": budget.max_turns, "max_budget_usd": cap}
    state.totals.add(stage["llm"])
    if state.tokens > state.budget.max_tokens or result.num_turns > budget.max_turns:
        return "budget_exhausted"
    stage["text"] = result.text[-4000:]
    if not result.ok and result.raw_meta.get("quota"):
        state.status = "quota_paused"
        return "quota_paused"
    if not result.ok:
        stage["detail"] = result.error
        return "driver_error"
    return "ok"


def node_intake(ctx: Context, state: RunState, stage: dict[str, Any]) -> str:
    req = state.request
    prompt = prompts.render(prompts.INTAKE, title=req["title"], body=req["body"])
    outcome = _llm(ctx, state, stage, "intake", prompt)
    if outcome != "ok":
        return outcome
    decision = extract_json_object(stage.get("text", "")) or {}
    state.artifacts["intake"] = decision
    verdict = str(decision.get("decision", "clarify"))
    if verdict == "approve":
        return "approved"
    if verdict == "reject":
        return "rejected"
    if not decision:
        decision = {"decision": "clarify", "questions": ["Could you restate the request?"]}
        state.artifacts["intake"] = decision
    return "clarify"


def node_user_reply(ctx: Context, state: RunState, stage: dict[str, Any]) -> str:
    decision = state.artifacts.get("intake", {})
    if decision.get("decision") == "reject":
        state.status = "rejected"
        text = f"Rejected at intake: {decision.get('reason', '')}"
    else:
        state.status = "awaiting_user"
        questions = "\n".join(f"- {q}" for q in decision.get("questions", []))
        text = f"Need clarification before spending dev budget:\n{questions}"
    state.result["user_reply"] = text
    if state.issue:
        ctx.github.comment(int(state.issue["number"]), f"Orchestrator `{state.run_id}`: {text}")
    return "paused"


def co_author(state: RunState) -> str:
    if state.driver == "codex":
        return "Co-Authored-By: Codex <codex@localhost.invalid>"
    return CO_AUTHOR


def node_pm(ctx: Context, state: RunState, stage: dict[str, Any]) -> str:
    issue = int(state.issue["number"])
    slug = slugify(str(state.artifacts.get("intake", {}).get("slug") or state.request["title"]))
    state.branch = state.branch or f"agent/{issue}-{slug}"
    path = ctx.worktrees_dir / state.run_id
    if not state.worktree:
        ctx.git.create_worktree(path, state.branch)
    state.worktree = str(path)
    ctx.store.save(state)
    prompt = prompts.render(
        prompts.PM,
        issue=issue,
        title=state.request["title"],
        body=state.request["body"],
        intake_reason=state.artifacts.get("intake", {}).get("reason", ""),
    )
    outcome = _llm(ctx, state, stage, "pm", prompt)
    if outcome != "ok":
        return outcome
    msg = f"docs(spec): {state.request['title']}\n\nRefs #{issue}\n\n{co_author(state)}"
    stage["committed"] = ctx.git.commit_all(path, msg)
    return "ok"


def node_eng_review(ctx: Context, state: RunState, stage: dict[str, Any]) -> str:
    prompt = prompts.render(
        prompts.ENG_REVIEW, issue=state.issue["number"], title=state.request["title"]
    )
    outcome = _llm(ctx, state, stage, "eng_review", prompt)
    if outcome == "ok":
        state.artifacts["plan"] = stage.get("text", "")
    return outcome


def reproduce(ctx: Context, state: RunState, stage: dict[str, Any]) -> str:
    issue = int(state.issue["number"])
    path = gates.regression_path(Path(state.worktree), issue)
    prompt = (
        f"Only create backend/tests/{path.name}. Write a failing assertion for the reported "
        f"bug. No other edits. {state.request['body']}"
    )
    red: dict[str, Any] = {}
    stage["regression"] = red
    outcome = _llm(ctx, state, red, "dev", prompt)
    if outcome != "ok":
        return outcome
    proof = gates.regression(Path(state.worktree), issue)
    if not proof:
        stage["detail"] = "No isolated failing assertion before the fix"
        return "driver_error"
    if not ctx.git.commit_all(
        Path(state.worktree), f"test: reproduce bug before fix\n\nRefs #{issue}"
    ):
        return "driver_error"
    state.artifacts["regression"] = proof
    red["sha256"] = proof
    ctx.store.save(state)
    return "ok"


def node_dev(ctx: Context, state: RunState, stage: dict[str, Any]) -> str:
    issue = int(state.issue["number"])
    feedback = ""
    if "bug" in state.request.get("labels", []):
        if not state.artifacts.get("regression"):
            outcome = reproduce(ctx, state, stage)
            if outcome != "ok":
                return outcome
        feedback = f"Keep backend/tests/test_regression_{issue}.py unchanged. Fix the cause."
    if state.retries:
        feedback += prompts.render(
            prompts.RETRY_FEEDBACK,
            attempt=state.retries,
            tail=state.artifacts.get("qa_failure", "")[-2500:],
        )
    prompt = prompts.render(
        prompts.DEV,
        branch=state.branch,
        issue=issue,
        title=state.request["title"],
        body=state.request["body"],
        plan=state.artifacts.get("plan", ""),
        qa_cmd=QA_BACKEND_CMD,
        feedback=feedback,
    )
    outcome = _llm(ctx, state, stage, "dev", prompt)
    if outcome != "ok":
        return outcome
    attempt = state.retries + 1
    msg = (
        f"feat: {state.request['title']} (attempt {attempt})\n\n"
        f"Closes #{issue}\n\n{co_author(state)}"
    )
    committed = ctx.git.commit_all(Path(state.worktree), msg)
    stage["committed"] = committed
    state.artifacts["dev_commits"] = int(state.artifacts.get("dev_commits", 0)) + int(committed)
    return "ok"


def node_qa(ctx: Context, state: RunState, stage: dict[str, Any]) -> str:
    worktree = Path(state.worktree)
    report = ctx.qa.run(worktree)
    files = ctx.git.changed(worktree)
    security = ctx.scanner.scan(worktree, files)
    no_code = int(state.artifacts.get("dev_commits", 0)) == 0
    passed = report.passed and bool(security["ok"]) and not no_code
    stage["qa"] = {"passed": report.passed, "summary": report.summary, "steps": report.steps}
    stage["security"] = security
    state.result["test_summary"] = report.summary
    state.result["security"] = security
    if passed:
        return "pass"
    reasons = [s.get("tail", "") for s in report.steps if not s.get("ok")]
    if not security["ok"]:
        reasons.append(f"gitleaks: {security}")
    if no_code:
        reasons.append("dev agent produced no code changes")
    state.artifacts["qa_failure"] = "\n".join(str(r) for r in reasons)
    if state.retries >= state.budget.max_retries:
        stage["detail"] = f"retries {state.retries}/{state.budget.max_retries}"
        return "retries_exhausted"
    if state.remaining_usd < 0.01:
        return "budget_exhausted"
    state.retries += 1
    return "fail_retry"


def node_red_team(ctx: Context, state: RunState, stage: dict[str, Any]) -> str:
    tree = Path(state.worktree)
    proof = state.artifacts.get("regression")
    if proof and not gates.regression(tree, int(state.issue["number"]), proof):
        stage["detail"] = "Regression changed or still failing"
        return "blocked"
    result = gates.red_team(tree, isinstance(ctx.driver, FakeDriver))
    state.result["red_team"] = stage["evidence"] = result
    return "pass" if result.get("ok") else "blocked"


def node_browser(ctx: Context, state: RunState, stage: dict[str, Any]) -> str:
    result = gates.browser(Path(state.worktree), isinstance(ctx.driver, FakeDriver))
    state.result["browser"] = stage["evidence"] = result
    return (
        "pass"
        if result.get("ok")
        and (
            result.get("sha256") or (result.get("simulated") and isinstance(ctx.driver, FakeDriver))
        )
        else "blocked"
    )


def dev_line(state: RunState) -> str:
    dev = state.result.get("dev")
    if not dev:
        return "no deployer configured, nothing was deployed."
    verdict = "rolled out and passed the smoke check" if dev["ok"] else "failed and was rolled back"
    return f"image tag `{dev['tag']}` {verdict} on {dev['url']}."


def pr_body(state: RunState, spec_diff: str) -> str:
    t = state.totals
    stages = "\n".join(
        f"| {s['node']} | {s.get('outcome', '')} | {s.get('duration_s', '')} "
        f"| {'n/a' if state.driver == 'codex' else s.get('llm', {}).get('total_cost_usd', '')} |"
        for s in state.stages
    )
    browser = state.result.get("browser", {})
    red = state.result.get("red_team", {})
    proof = state.artifacts.get("regression", "not a bug run")
    sec = state.result.get("security", {})
    return f"""Closes #{state.issue["number"]}

Opened by the Turaq orchestrator, run `{state.run_id}` \
(local trace: `{state.run_id}.json`). Base: `{BASE_BRANCH}`. \
Not merged automatically: the human approval gate decides.

## Spec diff
```diff
{spec_diff[:6000]}
```

## Test report
**{state.result.get("test_summary", "")}**

Contract and cost skills: {red.get("skills", "simulated or unavailable")}.
Red-Team regression suite passed tests: {red.get("passed", "simulated or unavailable")}.
Chromium registration and listings. Local screenshot: {browser.get("file", "unavailable")}.
SHA256: {browser.get("sha256", "unavailable")}.
Regression red/green test SHA256: {proof}.
Run ceilings: {state.budget.max_tokens} tokens and {state.budget.max_iterations} steps.

## Security
{sec.get("tool")}: {sec.get("files_scanned")} changed files scanned, \
{sec.get("files_with_leaks")} with leaks.

## Run cost
Total {state.cost_label}, {t.input_tokens} input / {t.output_tokens} output tokens, \
{t.cache_read_input_tokens} cache-read tokens, {t.num_turns} turns, \
retries {state.retries}/{state.budget.max_retries}.

| node | outcome | seconds | USD |
|---|---|---|---|
{stages}

DEV: {dev_line(state)}
"""


def node_deploy_dev(ctx: Context, state: RunState, stage: dict[str, Any]) -> str:
    worktree = Path(state.worktree)
    if not isinstance(ctx.driver, FakeDriver) and (
        not state.result.get("browser", {}).get("sha256")
        or not state.result.get("red_team", {}).get("passed")
    ):
        stage["detail"] = "Missing verification evidence"
        return "deploy_error"
    try:
        ctx.git.push(worktree, state.branch)
        spec_diff = ctx.git.diff(worktree, "docs/specs/PRD.md", "docs/specs/ACCEPTANCE.md")
        state.artifacts["spec_diff"] = spec_diff[:6000]
        if ctx.deployer is not None:
            tag = state.run_id.split("-")[0].lower()
            state.result["dev"] = ctx.deployer.deploy_dev(worktree, tag)
        labels = ["ai-agent", "bug" if "bug" in state.request.get("labels", []) else "feature"]
        if state.request.get("source") == "phone":
            labels.append("phone-triggered")
        pr = ctx.github.create_pr(
            state.branch, state.request["title"], pr_body(state, spec_diff), labels
        )
    except (RuntimeError, DeployError) as exc:
        stage["detail"] = str(exc)
        state.result["escalation"] = str(exc)
        return "deploy_error"
    state.result["pr"] = pr
    ctx.github.comment(
        int(state.issue["number"]), f"PR opened: {pr['url']}\nDEV: {dev_line(state)}"
    )
    dev = stage["dev"] = state.result.get("dev")
    if dev and not dev["ok"]:
        state.result["escalation"] = f"DEV rollout failed: {dev.get('error', '')}"
        return "deploy_error"
    return "pr_opened"


def node_human_gate(ctx: Context, state: RunState, stage: dict[str, Any]) -> str:
    state.status = "awaiting_human_approval"
    return "paused"


def node_deploy_prod(ctx: Context, state: RunState, stage: dict[str, Any]) -> str:
    """Reached only through `approve`. Never merges; promotes the images DEV ran."""
    dev = state.result.get("dev")
    if ctx.deployer is None or not dev:
        state.status = "approved_for_prod"
        state.result["prod"] = "approval recorded; this run deployed nothing"
        return "paused"
    try:
        prod = ctx.deployer.promote(str(dev["tag"]))
    except (RuntimeError, DeployError) as exc:
        prod = {"ok": False, "rolled_back": False, "error": str(exc)}
    state.result["prod"] = stage["prod"] = prod
    state.status = "promoted_to_prod" if prod["ok"] else "escalated"
    if not prod["ok"]:
        state.result["escalation"] = f"PROD promotion failed: {prod.get('error', '')}"
    ctx.github.comment(
        int(state.issue["number"]),
        f"PROD promotion approved by {state.result.get('approved_by')}: "
        f"{'succeeded' if prod['ok'] else 'failed'} (tag {dev['tag']}).",
    )
    return "paused"


def node_escalate(ctx: Context, state: RunState, stage: dict[str, Any]) -> str:
    state.status = "escalated"
    last = state.stages[-2] if len(state.stages) > 1 else {}
    reason = state.result.get("escalation") or (
        f"{last.get('node')}: {last.get('outcome')} {last.get('detail', '')}".strip()
    )
    state.result["escalation"] = reason
    if state.issue:
        ctx.github.comment(
            int(state.issue["number"]),
            f"Orchestrator `{state.run_id}` escalated to a human: {reason}",
        )
    return "paused"


NODES: dict[str, NodeFn] = {
    "intake": node_intake,
    "user_reply": node_user_reply,
    "pm": node_pm,
    "eng_review": node_eng_review,
    "dev": node_dev,
    "qa": node_qa,
    "red_team": node_red_team,
    "browser": node_browser,
    "deploy_dev": node_deploy_dev,
    "human_gate": node_human_gate,
    "deploy_prod": node_deploy_prod,
    "escalate": node_escalate,
}


class Runner:
    def __init__(self, ctx: Context) -> None:
        self.ctx = ctx
        self.progress: Callable[[str], None] | None = None  # told before each stage

    def report(self, run_id: str, node: str) -> None:
        if self.progress is None:
            return
        try:
            self.progress(f"[{run_id}] {TITLES[node]}")
        except (OSError, RuntimeError):
            pass  # a lost notification must not stop a paid run

    def ensure_issue(self, state: RunState) -> None:
        if state.issue:
            return
        kind = "bug" if "bug" in state.request.get("labels", []) else "feature"
        labels = [kind, "ai-agent", *state.request.get("labels", [])]
        if state.request.get("source") == "phone":
            labels.append("phone-triggered")
        labels = list(dict.fromkeys(labels))
        body = f"{state.request['body']}\n\nCreated by orchestrator run `{state.run_id}`."
        state.issue = self.ctx.github.create_issue(state.request["title"], body, labels)
        state.request["labels"] = labels
        self.ctx.store.save(state)

    def step(self, state: RunState) -> None:
        node = state.current_node
        stage: dict[str, Any] = {"node": node, "attempt": state.retries + 1, "started_at": utcnow()}
        state.stages.append(stage)
        self.ctx.store.save(state)  # a crash inside the node leaves current_node for --resume
        if node not in ("user_reply", "human_gate"):
            self.report(state.run_id, node)
        started = time.monotonic()
        try:
            outcome = NODES[node](self.ctx, state, stage)
        except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
            stage["detail"] = type(exc).__name__
            outcome = {
                "deploy_dev": "deploy_error",
                "red_team": "blocked",
                "browser": "blocked",
            }.get(node, "driver_error")
            if node in PAUSE_NODES or node == "qa":
                state.status = "escalated"
                state.result["escalation"] = f"{node}: {type(exc).__name__}"
                outcome = "paused"
        stage.update(outcome=outcome, ended_at=utcnow())
        stage["duration_s"] = round(time.monotonic() - started, 3)
        if node in PAUSE_NODES or outcome in ("quota_paused", "paused"):
            self.ctx.store.save(state)
            return
        self.transition(state, node, outcome)

    def transition(self, state: RunState, src: str, outcome: str) -> None:
        dst = route(src, outcome)
        state.transitions.append({"from": src, "to": dst, "outcome": outcome, "at": utcnow()})
        state.current_node = dst
        self.ctx.store.save(state)

    def resume(self, state: RunState) -> RunState:
        if state.status == "quota_paused":
            if state.current_node not in state.budget.nodes or not state.issue:
                raise ValueError("Invalid checkpoint")
            state.status = "running"
        return self.run(state)

    def run(self, state: RunState) -> RunState:
        self.ensure_issue(state)
        while not state.done:
            if (
                len(state.stages) >= state.budget.max_iterations
                and state.current_node != "escalate"
            ):
                state.result["escalation"] = "Run iteration budget exhausted"
                state.transitions.append(
                    {
                        "from": state.current_node,
                        "to": "escalate",
                        "outcome": "iteration_limit",
                        "at": utcnow(),
                    }
                )
                state.current_node = "escalate"
            self.step(state)
        return state

    def answer(self, state: RunState, text: str) -> RunState:
        """Clarification answered (phone or CLI): append it and go back to intake."""
        if state.status != "awaiting_user":
            raise ValueError(f"run {state.run_id} is {state.status}, not awaiting_user")
        state.request["body"] += f"\n\nClarification from requester:\n{text}"
        state.status = "running"
        self.transition(state, "user_reply", "user_answered")
        return self.run(state)

    def approve(self, state: RunState, approver: str) -> RunState:
        if (state.result.get("dev") or {}).get("promotable") is False:
            raise ValueError("Local DEV previews cannot be promoted")
        if state.status != "awaiting_human_approval":
            raise ValueError(f"run {state.run_id} is {state.status}, not awaiting approval")
        state.result["approved_by"] = approver
        state.status = "running"
        self.transition(state, "human_gate", "human_approved")
        return self.run(state)
