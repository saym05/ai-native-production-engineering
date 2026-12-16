from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import patch

from orchestrator.graph import Runner
from orchestrator.state import RunState
from orchestrator.tools import FakeGitHub


def test_token_ceiling_stops_before_another_call(make_ctx: Any, state: RunState) -> None:
    ctx = make_ctx()
    state.budgets["max_tokens"] = 125
    final = Runner(ctx).run(state)
    assert final.status == "escalated"
    assert len(ctx.driver.calls) == 1


def test_iteration_ceiling(make_ctx: Any, state: RunState) -> None:
    state.budgets["max_iterations"] = 2
    final = Runner(make_ctx()).run(state)
    assert final.status == "escalated"
    assert len(final.stages) == 3


def test_safe_trace_excludes_request_and_model_output(
    make_ctx: Any, state: RunState, tmp_path: Path
) -> None:
    state.request["body"] = "SENSITIVE TEST CONTENT"
    Runner(make_ctx()).run(state)
    safe = next((tmp_path / "runs" / "traces").glob("*.json")).read_text()
    assert "SENSITIVE" not in safe and "Spec updated" not in safe
    assert [s["node"] for s in json.loads(safe)["stages"]][-4:] == [
        "red_team",
        "browser",
        "deploy_dev",
        "human_gate",
    ]


def test_browser_failure_blocks_publication(make_ctx: Any, state: RunState) -> None:
    ctx = make_ctx()
    with patch("orchestrator.graph.gates.browser", return_value={"ok": False}):
        final = Runner(ctx).run(state)
    assert final.status == "escalated"
    assert isinstance(ctx.github, FakeGitHub)
    assert not ctx.github.prs


def test_assertion_required_for_red_phase(tmp_path: Path) -> None:
    from orchestrator.gates import pytest_gate
    from orchestrator.tools import CmdResult

    for output, expected in [
        ("E   assert False\nFAILED test_file.py::test_case", True),
        ("ImportError\nFAILED test_file.py", False),
        ("ERROR no database", False),
    ]:
        with patch("orchestrator.sandbox.docker", return_value=CmdResult(1, output)):
            assert pytest_gate(tmp_path, ["tests/test_case.py"])[1] is expected


def test_bug_missing_repro_stops_development(make_ctx: Any, state: RunState) -> None:
    state.request["labels"] = ["bug"]
    ctx = make_ctx()
    with patch("orchestrator.graph.gates.regression", return_value=""):
        final = Runner(ctx).run(state)
    assert final.status == "escalated"
    assert not ctx.github.prs and ctx.qa.calls == 0


def test_bug_proof_is_rechecked(make_ctx: Any, state: RunState) -> None:
    state.request["labels"] = ["bug"]
    ctx = make_ctx()
    with patch("orchestrator.graph.gates.regression", side_effect=["proof", ""]) as gate:
        final = Runner(ctx).run(state)
    assert final.status == "escalated"
    assert gate.call_args.args[-1] == "proof"
    assert not ctx.github.prs


def test_driver_with_missing_browser_evidence_cannot_push(make_ctx: Any, state: RunState) -> None:
    ctx = make_ctx()
    with patch("orchestrator.graph.gates.browser", return_value={"ok": True}):
        result = Runner(ctx).run(state)
    assert result.status == "escalated" and not ctx.github.prs
