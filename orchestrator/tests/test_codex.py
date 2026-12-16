import json
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from orchestrator.cli import new_state
from orchestrator.codex_driver import CodexDriver, clean_env, files, parse_events, transfer
from orchestrator.telegram_bot import format_result

MESSAGE = {"type": "item.completed", "item": {"type": "agent_message", "text": "ok"}}
DONE = {
    "type": "turn.completed",
    "usage": {"input_tokens": 100, "cached_input_tokens": 70, "output_tokens": 8},
}


def test_codex_jsonl() -> None:
    lines = [{"type": "thread.started"}, MESSAGE, DONE]
    output = "\n".join(map(json.dumps, lines))
    result = parse_events(output, 0)
    assert result.ok and result.text == "ok" and result.num_turns == 1
    assert result.usage == {"input_tokens": 100, "output_tokens": 8, "cache_read_input_tokens": 70}
    assert not parse_events(output, 1).ok
    assert not parse_events(json.dumps(MESSAGE), 0).ok
    assert not parse_events("not json", 0).ok


def test_limit_does_not_record_error_payload() -> None:
    failure = {"type": "turn.failed", "error": {"message": "You've hit your usage limit. private"}}
    result = parse_events(json.dumps(failure), 1)
    assert not result.ok and result.raw_meta["quota"]
    assert "private" not in str(result.metrics())
    assert "quota" not in parse_events('{"type":"error","message":"auth error"}', 1).raw_meta
    state = new_state("test", "test", "cli", [], "codex", 3)
    assert "USD unavailable" in format_result(state)


def test_no_key_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("GH_TOKEN", "OPENAI_API_KEY", "TURAQ_ORCH_TELEGRAM_TOKEN", "ANTHROPIC_API_KEY"):
        monkeypatch.setenv(name, "test")
        assert name not in clean_env()


def test_dev_import_only_scoped_changes(tmp_path: Path) -> None:
    tree = tmp_path / "snapshot"
    cwd = tmp_path / "agent"
    src = Path("backend/app/a.py")
    for root in (tree, cwd):
        (root / src).parent.mkdir(parents=True)
        (root / src).write_text("before")
    before = files(tree, "dev")
    (tree / src).write_text("after")
    (tree / "ignore").write_text("unexpected")
    transfer(tree, cwd, "dev", before)
    assert (cwd / src).read_text() == "after"
    assert not (cwd / "ignore").exists()
    with pytest.raises(ValueError):
        transfer(tree, cwd, "dev", before)


def test_paused_pm_discards_snapshot(tmp_path: Path) -> None:
    def run(argv: list[str], **kw: object) -> subprocess.CompletedProcess[str]:
        assert "--ephemeral" in argv and "read-only" in argv
        assert "chatgpt" in " ".join(argv)
        failure = {"type": "turn.failed", "error": {"message": "usage limit reached"}}
        return subprocess.CompletedProcess(argv, 1, json.dumps(failure), "")

    with (
        patch("orchestrator.codex_driver.task_prompt", return_value="task"),
        patch("orchestrator.codex_driver.signed_in", return_value=True),
        patch("orchestrator.codex_driver.snapshot", return_value=tmp_path),
        patch("orchestrator.codex_driver.subprocess.run", side_effect=run),
        patch("orchestrator.codex_driver.transfer") as transfer_mock,
    ):
        result = CodexDriver().call("pm", "prompt", tmp_path, 4, 0.4)
    assert not result.ok and result.raw_meta["quota"]
    transfer_mock.assert_not_called()


def test_validated_patch(tmp_path: Path) -> None:
    from orchestrator.codex_driver import apply_edits

    f = tmp_path / "docs/specs/PRD.md"
    f.parent.mkdir(parents=True)
    f.write_text("one two two")

    def propose(path: str, old: str) -> str:
        return json.dumps(
            {"summary": "ok", "edits": [{"path": path, "old": old, "new": "updated"}]}
        )

    for path, old in [("../escape", ""), ("backend/app/a.py", ""), ("docs/specs/PRD.md", "two")]:
        with pytest.raises(ValueError):
            apply_edits(tmp_path, "pm", propose(path, old))
    apply_edits(tmp_path, "pm", propose("docs/specs/PRD.md", "one"))
    assert f.read_text() == "updated two two"
