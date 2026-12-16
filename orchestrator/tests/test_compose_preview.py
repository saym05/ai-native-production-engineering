from pathlib import Path
from unittest.mock import patch

import pytest

from orchestrator.cli import select_deployer
from orchestrator.compose_preview import ComposeDeployer, ComposePreview
from orchestrator.deploy import DeployError
from orchestrator.state import RunState
from orchestrator.telegram_bot import format_result


def test_local_only(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, state: RunState) -> None:
    monkeypatch.setenv("TURAQ_ORCH_DEPLOY", "compose")
    deploy = select_deployer()
    assert isinstance(deploy, ComposeDeployer)
    with (
        patch.object(ComposePreview, "docker", side_effect=["", "", "", "", "127.0.0.1:18080"]),
        patch("orchestrator.compose_preview.smoke") as probe,
    ):
        dev = deploy.deploy_dev(tmp_path, "test")
    probe.assert_called_once_with(18080)
    assert dev["url"] == "http://127.0.0.1:18080"
    state.status = "awaiting_human_approval"
    state.result["dev"] = dev
    assert "/approve" not in format_result(state)
    with pytest.raises(DeployError):
        deploy.promote("test")


def test_public_port_fails_and_cleans_up(tmp_path: Path) -> None:
    with (
        patch.object(
            ComposePreview, "docker", side_effect=["", "", "", "", "0.0.0.0:18080", ""]
        ) as run,
        pytest.raises(DeployError),
    ):
        ComposePreview("test").start(tmp_path)
    assert run.call_args.args[-1] == "down"


def test_cannot_replace_active_preview(tmp_path: Path) -> None:
    with (
        patch.object(ComposePreview, "docker", return_value="existing") as run,
        pytest.raises(DeployError),
    ):
        ComposePreview("test").start(tmp_path)
    assert run.call_count == 1
