"""Every edge of the graph, driven by the fake driver. No claude, gh or git calls."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

import pytest

from orchestrator.cli import new_state
from orchestrator.graph import EDGES, Context, Runner, route
from orchestrator.llm import LLMResult, default_fake
from orchestrator.state import RunState
from orchestrator.tools import FakeGitHub, FakeQA

MakeCtx = Callable[..., Context]


def hops(state: RunState) -> list[str]:
    return [f"{t['from']}->{t['to']}" for t in state.transitions]


def intake_says(decision: str, questions: list[str] | None = None) -> Callable[..., LLMResult]:
    def script(node: str, prompt: str, n: int) -> LLMResult:
        if node == "intake":
            body = {"decision": decision, "reason": "because", "questions": questions or []}
            return LLMResult(True, json.dumps(body), 0.01, {"input_tokens": 10}, 1, 5)
        return default_fake(node, 0.01)

    return script


def test_happy_path_stops_at_human_gate_without_merge(make_ctx: MakeCtx, state: RunState) -> None:
    ctx = make_ctx()
    final = Runner(ctx).run(state)
    assert final.status == "awaiting_human_approval"
    assert hops(final) == [
        "intake->pm",
        "pm->eng_review",
        "eng_review->dev",
        "dev->qa",
        "qa->red_team",
        "red_team->browser",
        "browser->deploy_dev",
        "deploy_dev->human_gate",
    ]
    gh = ctx.github
    assert isinstance(gh, FakeGitHub)
    assert gh.issues[0]["labels"] == ["feature", "ai-agent", "backend"]
    assert "Closes #900" in str(gh.prs[0]["body"])
    assert gh.prs[0]["branch"] == "agent/900-show-price-history-on-a-listing"
    assert final.totals.cost_usd == pytest.approx(0.04)
    assert final.totals.input_tokens == 400
    # persisted after every transition and readable back
    saved = ctx.store.load(final.run_id)
    assert saved.transitions == final.transitions
    assert saved.status == "awaiting_human_approval"


def test_human_approval_records_prod_promotion(make_ctx: MakeCtx, state: RunState) -> None:
    runner = Runner(make_ctx())
    final = runner.approve(runner.run(state), "owner")
    assert final.status == "approved_for_prod"
    assert hops(final)[-1] == "human_gate->deploy_prod"
    assert final.result["approved_by"] == "owner"


def test_intake_reject_replies_and_spends_no_dev_budget(make_ctx: MakeCtx, state: RunState) -> None:
    ctx = make_ctx(script=intake_says("reject"))
    final = Runner(ctx).run(state)
    assert final.status == "rejected"
    assert hops(final) == ["intake->user_reply"]
    assert final.result["user_reply"].startswith("Rejected at intake")
    assert [c[0] for c in ctx.driver.calls] == ["intake"]  # type: ignore[attr-defined]


def test_intake_clarify_then_answer_resumes(make_ctx: MakeCtx, state: RunState) -> None:
    answers = iter(["clarify", "approve"])

    def script(node: str, prompt: str, n: int) -> LLMResult:
        if node == "intake":
            body = {"decision": next(answers), "reason": "r", "questions": ["Which listing?"]}
            return LLMResult(True, json.dumps(body), 0.01, {}, 1, 5)
        return default_fake(node, 0.01)

    runner = Runner(make_ctx(script=script))
    paused = runner.run(state)
    assert paused.status == "awaiting_user"
    assert "Which listing?" in paused.result["user_reply"]
    final = runner.answer(paused, "Any listing, oldest change first")
    assert final.status == "awaiting_human_approval"
    assert hops(final)[:3] == ["intake->user_reply", "user_reply->intake", "intake->pm"]


def test_qa_fail_then_retry_passes(make_ctx: MakeCtx, state: RunState) -> None:
    ctx = make_ctx(verdicts=[False, True])
    final = Runner(ctx).run(state)
    assert final.status == "awaiting_human_approval"
    assert "qa->dev" in hops(final)
    assert final.retries == 1
    dev_prompts = [c for c in ctx.driver.calls if c[0] == "dev"]  # type: ignore[attr-defined]
    assert len(dev_prompts) == 2


def test_retries_exhausted_escalates(make_ctx: MakeCtx, state: RunState) -> None:
    ctx = make_ctx(verdicts=[False])
    final = Runner(ctx).run(state)
    assert final.status == "escalated"
    assert final.retries == 2
    assert hops(final).count("qa->dev") == 2
    assert hops(final)[-1] == "qa->escalate"
    assert isinstance(ctx.qa, FakeQA) and ctx.qa.calls == 3
    assert "retries 2/2" in final.result["escalation"]


def test_budget_exhausted_escalates_before_overspending(make_ctx: MakeCtx, state: RunState) -> None:
    # each call costs $1.40 against a $3.00 run budget: intake+pm fit, eng_review gets the
    # remaining $0.20 (node cap clipped), then dev finds less than one cent left
    ctx = make_ctx(cost_per_call=1.40)
    final = Runner(ctx).run(state)
    assert final.status == "escalated"
    assert hops(final)[-1] == "dev->escalate"
    assert final.transitions[-1]["outcome"] == "budget_exhausted"
    caps = [c[2] for c in ctx.driver.calls]  # type: ignore[attr-defined]
    assert caps == [0.15, 0.45, 0.2]


def test_qa_fail_with_budget_gone_escalates_on_budget(make_ctx: MakeCtx, state: RunState) -> None:
    def script(node: str, prompt: str, n: int) -> LLMResult:
        return default_fake(node, 0.75)  # 4 calls = $3.00

    final = Runner(make_ctx(script=script, verdicts=[False])).run(state)
    assert final.status == "escalated"
    assert final.transitions[-1] == final.transitions[-1] | {
        "from": "qa",
        "to": "escalate",
        "outcome": "budget_exhausted",
    }


def test_driver_error_escalates_with_exact_message(make_ctx: MakeCtx, state: RunState) -> None:
    def script(node: str, prompt: str, n: int) -> LLMResult:
        return LLMResult(False, "", error="Failed to authenticate: OAuth session expired")

    ctx = make_ctx(script=script)
    final = Runner(ctx).run(state)
    assert final.status == "escalated"
    assert hops(final) == ["intake->escalate"]
    assert "OAuth session expired" in final.result["escalation"]
    gh = ctx.github
    assert isinstance(gh, FakeGitHub)
    assert "escalated" in gh.comments[-1][1]


@pytest.mark.parametrize("node", ["pm", "eng_review", "dev"])
def test_driver_error_on_any_llm_node_escalates(
    make_ctx: MakeCtx, state: RunState, node: str
) -> None:
    def script(n_: str, prompt: str, n: int) -> LLMResult:
        if n_ == node:
            return LLMResult(False, "", error="boom")
        return default_fake(n_, 0.01)

    final = Runner(make_ctx(script=script)).run(state)
    assert hops(final)[-1] == f"{node}->escalate"


def test_secret_leak_fails_qa(make_ctx: MakeCtx, state: RunState) -> None:
    final = Runner(make_ctx(leaks=1)).run(state)
    assert final.status == "escalated"
    assert "gitleaks" in final.artifacts["qa_failure"]


def test_pr_failure_escalates(make_ctx: MakeCtx, state: RunState) -> None:
    final = Runner(make_ctx(fail_pr=True)).run(state)
    assert hops(final)[-1] == "deploy_dev->escalate"
    assert "simulated" in final.result["escalation"]


def test_phone_runs_get_phone_label(make_ctx: MakeCtx, state: RunState) -> None:
    state.request["source"] = "phone"
    ctx = make_ctx()
    Runner(ctx).run(state)
    gh = ctx.github
    assert isinstance(gh, FakeGitHub)
    assert "phone-triggered" in gh.issues[0]["labels"]  # type: ignore[operator]
    assert "phone-triggered" in gh.prs[0]["labels"]  # type: ignore[operator]


def test_resume_after_crash_continues_from_persisted_node(
    make_ctx: MakeCtx, state: RunState
) -> None:
    def crash_in_dev(node: str, prompt: str, n: int) -> LLMResult:
        if node == "dev":
            raise KeyboardInterrupt  # process killed mid-node
        return default_fake(node, 0.01)

    ctx = make_ctx(script=crash_in_dev)
    with pytest.raises(KeyboardInterrupt):
        Runner(ctx).run(state)
    on_disk = ctx.store.load(state.run_id)
    assert on_disk.current_node == "dev" and on_disk.status == "running"
    resumed = Runner(make_ctx()).run(on_disk)  # fresh process, same run file
    assert resumed.status == "awaiting_human_approval"
    assert resumed.issue == on_disk.issue  # no second Issue
    assert resumed.totals.cost_usd == pytest.approx(0.04)


def fresh(max_usd: float = 3.0) -> RunState:
    return new_state("Show price history", "body", "cli", [], "fake", max_usd)


def flat_cost(cost: float) -> Callable[..., LLMResult]:
    def script(node: str, prompt: str, n: int) -> LLMResult:
        return default_fake(node, cost)

    return script


def fail_on(target: str) -> Callable[..., LLMResult]:
    def script(node: str, prompt: str, n: int) -> LLMResult:
        if node == target:
            return LLMResult(False, "", error="boom")
        return default_fake(node, 0.01)

    return script


@pytest.mark.parametrize(
    ("node", "max_usd", "cost"),
    [("intake", 0.0, 0.01), ("pm", 3.0, 3.0), ("eng_review", 3.0, 1.5), ("dev", 3.0, 1.0)],
)
def test_budget_exhausted_before_each_llm_node(
    make_ctx: MakeCtx, node: str, max_usd: float, cost: float
) -> None:
    final = Runner(make_ctx(script=flat_cost(cost))).run(fresh(max_usd))
    assert final.status == "escalated"
    assert (final.transitions[-1]["from"], final.transitions[-1]["outcome"]) == (
        node,
        "budget_exhausted",
    )


def test_fake_scenarios_cover_every_edge_in_the_table(make_ctx: MakeCtx) -> None:
    """Run every scenario and assert the union of taken edges equals EDGES exactly."""
    runs: list[RunState] = []
    runner = Runner(make_ctx())
    runs.append(runner.approve(runner.run(fresh()), "owner"))
    runs.append(Runner(make_ctx(script=intake_says("reject"))).run(fresh()))
    answers = iter(["clarify", "approve"])

    def clarify_then_approve(node: str, prompt: str, n: int) -> LLMResult:
        if node == "intake":
            body = {"decision": next(answers), "reason": "r", "questions": ["q?"]}
            return LLMResult(True, json.dumps(body), 0.01, {}, 1, 1)
        return default_fake(node, 0.01)

    r = Runner(make_ctx(script=clarify_then_approve))
    runs.append(r.answer(r.run(fresh()), "answer"))
    runs.append(Runner(make_ctx(verdicts=[False])).run(fresh()))  # fail_retry, exhausted
    runs.append(Runner(make_ctx(script=flat_cost(0.75), verdicts=[False])).run(fresh()))
    for _node, max_usd, cost in [
        ("intake", 0.0, 0.01),
        ("pm", 3.0, 3.0),
        ("eng_review", 3.0, 1.5),
        ("dev", 3.0, 1.0),
    ]:
        runs.append(Runner(make_ctx(script=flat_cost(cost))).run(fresh(max_usd)))
    for node in ("intake", "pm", "eng_review", "dev"):
        runs.append(Runner(make_ctx(script=fail_on(node))).run(fresh()))
    runs.append(Runner(make_ctx(fail_pr=True)).run(fresh()))
    from unittest.mock import patch

    for gate in ("red_team", "browser"):
        with patch(f"orchestrator.graph.gates.{gate}", return_value={"ok": False}):
            runs.append(Runner(make_ctx()).run(fresh()))
    taken = {(t["from"], t["outcome"]) for run in runs for t in run.transitions}
    assert taken == {(e.src, e.outcome) for e in EDGES}
    for e in EDGES:
        assert route(e.src, e.outcome) == e.dst
    with pytest.raises(KeyError):
        route("qa", "maybe")


def test_run_file_is_valid_json(make_ctx: MakeCtx, state: RunState, tmp_path: Path) -> None:
    ctx = make_ctx()
    Runner(ctx).run(state)
    data = json.loads(ctx.store.path(state.run_id).read_text(encoding="utf-8"))
    assert {"stages", "transitions", "totals", "budgets", "result"} <= data.keys()
    assert all("duration_s" in s for s in data["stages"])
