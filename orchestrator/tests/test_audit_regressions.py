"""Regressions from the security and QA audit (docs/security/AUDIT.md)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from orchestrator import llm, tools
from orchestrator.config import ALLOWED_TOOLS, BASE_BRANCH, QA_BACKEND_CMD, qa_env
from orchestrator.telegram_bot import Bot, spent_today

HOST_SECRETS = ("TURAQ_ORCH_TELEGRAM_TOKEN", "TURAQ_ORCH_STT_API_KEY")


def allowed(node: str, command: str) -> bool:
    """Claude Code prefix rules: `Bash(X:*)` permits X followed by any arguments."""
    for rule in ALLOWED_TOOLS[node]:
        if rule.startswith("Bash(") and rule.endswith(":*)"):
            prefix = rule[len("Bash(") : -len(":*)")]
            if command == prefix or command.startswith(prefix + " "):
                return True
    return False


@pytest.mark.parametrize(
    "command",
    [
        "uv run git push origin HEAD:main",
        "uv run gh pr merge 1 --merge",
        "uv run bash -c 'git push'",
        "uv run python -c 'print(1)'",
        "cd backend && uv run gh auth token",
        "git push origin HEAD",
        "gh pr merge 1",
    ],
)
def test_dev_agent_allow_list_does_not_reach_git_or_gh(command: str) -> None:
    assert not allowed("dev", command)


@pytest.mark.parametrize(
    "command",
    [
        "uv run ruff check .",
        "uv run ruff format --check .",
        "uv run mypy app",
        "uv run pytest -q",
        "uv run python -m scripts.export_openapi",
        "uv run alembic upgrade head",
        "cd backend && uv run pytest -q",
    ],
)
def test_dev_agent_allow_list_still_covers_the_quality_gate(command: str) -> None:
    assert allowed("dev", command)


def test_commands_run_on_agent_code_do_not_see_bot_secrets(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    for name in HOST_SECRETS:
        monkeypatch.setenv(name, "host-only")
    code = f"import os; print([os.environ.get(n) for n in {HOST_SECRETS!r}])"
    assert tools.sh([sys.executable, "-c", code], tmp_path).out == "[None, None]"


def test_claude_cli_does_not_receive_bot_secrets(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    for name in HOST_SECRETS:
        monkeypatch.setenv(name, "host-only")
    seen: dict[str, str] = {}

    def fake_run(argv: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        env = kwargs.get("env")
        seen.update(env if env is not None else dict(os.environ))
        return subprocess.CompletedProcess(argv, 0, stdout='{"is_error": false}', stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    llm.ClaudeCliDriver().call("intake", "hi", tmp_path, 1, 0.1)
    assert seen
    assert not set(HOST_SECRETS) & set(seen)


def test_secret_in_an_earlier_commit_fails_the_scan(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Attempt 1 commits a key, attempt 2 removes it: the push would still publish it."""
    (tmp_path / "clean.py").write_text("x = 1\n", encoding="utf-8")
    calls: list[list[str]] = []

    def fake_sh(argv: list[str], cwd: Path, **kwargs: Any) -> tools.CmdResult:
        calls.append(argv)
        return tools.CmdResult(3 if argv[1] == "git" else 0, "")

    monkeypatch.setattr(tools, "sh", fake_sh)
    result = tools.GitleaksScanner("gitleaks").scan(tmp_path, ["clean.py"])
    assert result["ok"] is False
    assert any(f"--log-opts=origin/{BASE_BRANCH}..HEAD" in argv for argv in calls)


def test_history_scan_fails_closed_when_the_base_branch_is_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """gitleaks exits 0 with "0 commits scanned" on an unknown revision range."""

    def fake_sh(argv: list[str], cwd: Path, **kwargs: Any) -> tools.CmdResult:
        missing = argv[:2] == ["git", "rev-parse"]
        return tools.CmdResult(128 if missing else 0, "")

    monkeypatch.setattr(tools, "sh", fake_sh)
    result = tools.GitleaksScanner("gitleaks").scan(tmp_path, [])
    assert result["ok"] is False


def test_group_chat_messages_do_not_start_runs() -> None:
    bot = Bot(_Silent(), {111}, None, lambda _t, _b: None)  # type: ignore[arg-type, return-value]
    bot.handle({"update_id": 1, "message": {"chat": {"id": 111, "type": "group"}, "text": "x"}})
    assert bot.transport.sent == []  # type: ignore[attr-defined]


def test_no_new_run_once_the_daily_budget_is_spent(tmp_path: Path) -> None:
    today = datetime.now(UTC).date().isoformat()
    for i in range(4):
        run = tmp_path / f"run{i}"
        run.mkdir()
        (run / "state.json").write_text(
            json.dumps({"created_at": f"{today}T01:00:00+00:00", "totals": {"cost_usd": 2.6}})
        )
    assert spent_today(tmp_path) == pytest.approx(10.4)
    bot = Bot(_Silent(), {111}, None, lambda _t, _b: None, spent=lambda: spent_today(tmp_path))  # type: ignore[arg-type, return-value]
    bot.handle({"update_id": 1, "message": {"chat": {"id": 111}, "text": "add a feature"}})
    assert "Daily budget" in bot.transport.sent[-1][1]  # type: ignore[attr-defined]


def test_qa_commands_do_not_see_host_secrets(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GH_TOKEN", "x")
    monkeypatch.setenv("SOME_API_KEY", "x")
    env = qa_env()
    assert "GH_TOKEN" not in env and "SOME_API_KEY" not in env
    assert env["GH_CONFIG_DIR"] != ""


class _Silent:
    def __init__(self) -> None:
        self.sent: list[tuple[int, str]] = []

    def send_message(self, chat_id: int, text: str) -> None:
        self.sent.append((chat_id, text))


def test_qa_gate_checks_the_contract_and_the_migrations() -> None:
    assert "alembic upgrade head" in QA_BACKEND_CMD and "alembic check" in QA_BACKEND_CMD
    assert "scripts.export_openapi" in QA_BACKEND_CMD
    assert "git diff --exit-code -- ../docs/specs/openapi.yaml" in QA_BACKEND_CMD
