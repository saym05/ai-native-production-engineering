from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from orchestrator.cli import new_state
from orchestrator.graph import Context
from orchestrator.llm import FakeDriver, Script
from orchestrator.state import RunState, RunStore
from orchestrator.tools import FakeGit, FakeGitHub, FakeQA, FakeScanner

MakeCtx = Callable[..., Context]


@pytest.fixture
def make_ctx(tmp_path: Path) -> MakeCtx:
    def _make(
        script: Script | None = None,
        verdicts: list[bool] | None = None,
        cost_per_call: float = 0.01,
        leaks: int = 0,
        fail_pr: bool = False,
    ) -> Context:
        return Context(
            driver=FakeDriver(script, cost_per_call=cost_per_call),
            github=FakeGitHub(fail_pr=fail_pr),
            git=FakeGit(),
            qa=FakeQA(verdicts or [True]),
            scanner=FakeScanner(leaks=leaks),
            store=RunStore(tmp_path / "runs"),
            repo_root=tmp_path,
            worktrees_dir=tmp_path / "worktrees",
        )

    return _make


@pytest.fixture
def state() -> RunState:
    return new_state(
        "Show price history on a listing",
        "GET /api/v1/listings/{id}/price-history returning PriceChange rows",
        "cli",
        ["backend"],
        "fake",
        3.00,
    )
