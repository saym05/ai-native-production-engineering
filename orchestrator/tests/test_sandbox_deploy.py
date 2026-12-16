"""The sandbox restrictions, the DEV/PROD stages and the phone approval. No Docker, no cluster."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from orchestrator import sandbox
from orchestrator.deploy import FakeDeployer, KindDeployer
from orchestrator.graph import Context, Runner
from orchestrator.state import RunState
from orchestrator.telegram_bot import Bot
from orchestrator.tools import GitCli

MakeCtx = Callable[..., Context]


def test_frontend_qa_can_write_vite_temp_on_read_only_image(tmp_path: Path) -> None:
    args = sandbox.run_args(tmp_path, ["npm", "test"], workdir="/work/frontend")
    assert "--read-only" in args
    assert "--tmpfs=/node_modules/.vite-temp:rw,mode=1777,size=32m" in args
    assert not any(
        arg.startswith("--tmpfs=/node_modules/") for arg in sandbox.run_args(tmp_path, ["pytest"])
    )


def test_a_sandboxed_process_gets_the_worktree_and_nothing_else(tmp_path: Path) -> None:
    (tmp_path / ".git").write_text("gitdir: elsewhere", encoding="utf-8")
    args = sandbox.run_args(tmp_path, ["pytest"])
    for flag in (
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--read-only",
        "--user=1000:1000",
        "--network=turaq-sbx",
    ):
        assert flag in args
    mounts = [args[i + 1] for i, a in enumerate(args) if a == "-v"]
    assert mounts == [f"{tmp_path}:/work", f"{tmp_path / '.git'}:/work/.git:ro"]
    assert not any(a.startswith("--env=HTTPS_PROXY") for a in args), "QA has no way out"
    assert not any(a in ("--privileged", "--network=host") for a in args)


def test_only_llm_nodes_get_the_proxy_and_the_credential_never_enters_argv(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CLAUDE_CODE_OAUTH_TOKEN", "sk-ant-oat01-not-a-real-token")
    monkeypatch.setenv("GH_TOKEN", "not-a-real-token-either")
    qa = sandbox.run_args(tmp_path, ["pytest"])
    llm = sandbox.run_args(tmp_path, ["claude"], llm=True)
    assert "--env=CLAUDE_CODE_OAUTH_TOKEN" in llm
    assert "--env=CLAUDE_CODE_OAUTH_TOKEN" not in qa
    assert not any("sk-ant" in a or "GH_TOKEN" in a for a in qa + llm)


def test_without_a_credential_the_driver_fails_before_starting_docker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for key in sandbox.CREDENTIALS:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(sandbox, "docker", lambda *a, **k: pytest.fail("docker was called"))
    result = sandbox.SandboxedClaudeDriver().call("intake", "hi", tmp_path, 1, 0.1)
    assert not result.ok and "credential" in result.error


def test_commit_refuses_a_repository_planted_inside_the_worktree(tmp_path: Path) -> None:
    (tmp_path / "backend" / ".git").mkdir(parents=True)
    with pytest.raises(RuntimeError, match="nested repository"):
        GitCli(tmp_path).commit_all(tmp_path, "x")


class Cluster:
    """Answers kubectl and docker calls; the rollout of the new tag can be made to fail."""

    def __init__(self, broken: bool = False) -> None:
        self.broken = broken
        self.images = {"api": "turaq-api:local", "worker": "turaq-api:local", "web": "web:old"}
        self.change = "0000000 previous release"
        self.calls: list[list[str]] = []

    def run(self, argv: list[str], stdin: str | None = None) -> tuple[int, str]:
        self.calls.append(argv)
        line = " ".join(argv)
        if "get deploy/" in line and "containers[0].image" in line:
            return 0, self.images[argv[-3].split("/")[1]]
        if "get job/api-migrate" in line:
            return 0, '{"spec":{"template":{"spec":{"containers":[{"image":"turaq-api:local"}]}}}}'
        if "log -1" in line:
            return 0, "1a2b3c4 add price history\n app/routers/listings.py | 9 +++"
        if "jsonpath={.spec.template.metadata.annotations" in line:
            return 0, self.change
        if "patch deploy/" in line:
            template = json.loads(argv[-1])["spec"]["template"]
            name = template["spec"]["containers"][0]["name"]
            self.images[name] = template["spec"]["containers"][0]["image"]
            if name == "api":
                self.change = template["metadata"]["annotations"]["turaq.kz/change"] or ""
        if "rollout status" in line and self.broken and self.images["api"].endswith(":t1"):
            return 1, "error: timed out waiting for the condition"
        return 0, ""


def test_a_healthy_rollout_migrates_first_and_keeps_the_new_images() -> None:
    cluster = Cluster()
    result = KindDeployer(kubectl=["kubectl"], run=cluster.run).roll_out("dev", "t1")
    assert result["ok"] and not result["rolled_back"]
    assert cluster.images["web"] == "turaq-web:t1"
    lines = [" ".join(c) for c in cluster.calls]
    migrated = next(i for i, c in enumerate(lines) if "wait --for=condition=complete" in c)
    assert migrated < next(i for i, c in enumerate(lines) if "patch deploy/" in c)


def test_a_failed_rollout_restores_the_images_that_were_running() -> None:
    cluster = Cluster(broken=True)
    before = dict(cluster.images)
    result = KindDeployer(kubectl=["kubectl"], run=cluster.run).roll_out("dev", "t1")
    assert not result["ok"] and result["rolled_back"]
    assert cluster.images == before


def test_the_rolled_out_commit_is_recorded_and_restored_on_rollback(tmp_path: Path) -> None:
    cluster = Cluster()
    deployer = KindDeployer(kubectl=["kubectl"], run=cluster.run)
    deployer.roll_out("dev", "t1", deployer.change_summary(tmp_path))
    assert cluster.change.startswith("1a2b3c4 add price history")

    broken = Cluster(broken=True)
    KindDeployer(kubectl=["kubectl"], run=broken.run).roll_out("dev", "t1", "bad commit")
    assert broken.change == "0000000 previous release"


def test_dev_is_deployed_before_the_gate_and_approval_promotes_the_same_tag(
    make_ctx: MakeCtx, state: RunState
) -> None:
    ctx = make_ctx()
    ctx.deployer = FakeDeployer()
    runner = Runner(ctx)
    final = runner.run(state)
    assert final.status == "awaiting_human_approval"
    tag = final.result["dev"]["tag"]
    assert ctx.deployer.calls == [("dev", tag)]

    done = runner.approve(final, "aman")
    assert done.status == "promoted_to_prod"
    assert ctx.deployer.calls == [("dev", tag), ("prod", tag)]


def test_a_failed_dev_rollout_escalates_and_never_reaches_prod(
    make_ctx: MakeCtx, state: RunState
) -> None:
    ctx = make_ctx()
    ctx.deployer = FakeDeployer(ok=False)
    final = Runner(ctx).run(state)
    assert final.status == "escalated"
    assert "DEV rollout failed" in final.result["escalation"]
    with pytest.raises(ValueError, match="not awaiting approval"):
        Runner(ctx).approve(final, "aman")


class Phone:
    def __init__(self) -> None:
        self.sent: list[str] = []

    def get_updates(self, offset: int, timeout: int) -> list[dict[str, Any]]:
        return []

    def send_message(self, chat_id: int, text: str) -> None:
        self.sent.append(text)

    def download_file(self, file_id: str) -> bytes:
        return b""


def message(text: str, chat: int = 7) -> dict[str, Any]:
    return {"update_id": 1, "message": {"chat": {"id": chat, "type": "private"}, "text": text}}


def test_approve_from_the_phone_promotes_and_strangers_cannot(
    make_ctx: MakeCtx, state: RunState
) -> None:
    ctx = make_ctx()
    ctx.deployer = FakeDeployer()
    runner = Runner(ctx)
    run_id = runner.run(state).run_id
    phone = Phone()
    bot = Bot(phone, {7}, runner, lambda title, body: state, spent=lambda: 0.0)

    bot.handle(message(f"/approve {run_id}", chat=8))
    assert [env for env, _ in ctx.deployer.calls] == ["dev"]
    bot.handle(message("/approve ../../etc/passwd"))
    assert phone.sent[-1].startswith("Usage")
    bot.handle(message(f"/approve {run_id}"))
    assert [env for env, _ in ctx.deployer.calls] == ["dev", "prod"]
    assert phone.sent[-1].startswith("PROD now runs tag")


def test_the_phone_hears_each_stage_and_a_dead_network_does_not_stop_the_run(
    make_ctx: MakeCtx, state: RunState
) -> None:
    phone = Phone()
    bot = Bot(phone, {7}, Runner(make_ctx()), lambda title, body: state, spent=lambda: 0.0)
    bot.handle(message("add price history"))
    stages = [s.split("] ", 1)[1] for s in phone.sent if s.startswith("[")]
    assert stages[0] == "1. Intake and Necessity Validator"
    assert stages[-1] == "6. Deploy to DEV and open PR with evidence"
    assert "5. QA and security" in stages

    def offline(_: str) -> None:
        raise OSError("network down")

    runner = Runner(make_ctx())
    runner.progress = offline
    state.run_id, state.current_node, state.stages = "offline-run", "intake", []
    state.status, state.issue, state.worktree, state.branch = "running", {}, "", ""
    assert runner.run(state).status == "awaiting_human_approval"
