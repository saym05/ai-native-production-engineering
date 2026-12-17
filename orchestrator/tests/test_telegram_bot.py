from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import pytest

from orchestrator.cli import new_state
from orchestrator.graph import Context, Runner
from orchestrator.llm import LLMResult, default_fake
from orchestrator.state import RunState
from orchestrator.telegram_bot import Bot, make_bot, parse_allowed, transcriber_from_env
from orchestrator.tools import FakeGitHub

MakeCtx = Callable[..., Context]
OWNER = 111


@dataclass
class FakeTransport:
    queued: list[dict[str, Any]] = field(default_factory=list)
    sent: list[tuple[int, str]] = field(default_factory=list)
    files: dict[str, bytes] = field(default_factory=dict)

    def get_updates(self, offset: int, timeout: int) -> list[dict[str, Any]]:
        out = [u for u in self.queued if u["update_id"] >= offset]
        self.queued = []
        return out

    def send_message(self, chat_id: int, text: str) -> None:
        self.sent.append((chat_id, text))

    def download_file(self, file_id: str) -> bytes:
        return self.files[file_id]


class FakeTranscriber:
    def transcribe(self, audio: bytes, filename: str) -> str:
        assert audio == b"OGG"
        return "Show price history on a listing"


def text_update(uid: int, text: str, chat: int = OWNER) -> dict[str, Any]:
    return {"update_id": uid, "message": {"chat": {"id": chat}, "text": text}}


def make(ctx: Context, transcriber: FakeTranscriber | None = None) -> tuple[Bot, FakeTransport]:
    transport = FakeTransport()

    def factory(title: str, body: str) -> RunState:
        return new_state(title, body, "phone", [], "fake", 3.0)

    return Bot(transport, {OWNER}, Runner(ctx), factory, transcriber), transport


def test_text_message_runs_full_graph_and_replies_with_links(make_ctx: MakeCtx) -> None:
    ctx = make_ctx()
    bot, transport = make(ctx)
    transport.queued.append(
        text_update(1, "Show price history on a listing\nGET .../price-history")
    )
    assert bot.poll_once() == 1
    assert bot.offset == 2
    final = transport.sent[-1][1]
    assert "Issue: https://github.invalid/" in final
    assert "PR: https://github.invalid/" in final
    assert "Tests: 33 passed" in final
    assert "Cost $0.0400" in final
    gh = ctx.github
    assert isinstance(gh, FakeGitHub)
    assert "phone-triggered" in gh.issues[0]["labels"]  # type: ignore[operator]
    assert gh.issues[0]["title"] == "Show price history on a listing"


def test_chat_not_on_allow_list_is_refused_and_nothing_runs(make_ctx: MakeCtx) -> None:
    ctx = make_ctx()
    bot, transport = make(ctx)
    transport.queued.append(text_update(5, "do something", chat=999))
    bot.poll_once()
    assert transport.sent == [(999, "This chat is not on the allow-list.")]
    assert ctx.driver.calls == []  # type: ignore[attr-defined]


def test_voice_without_stt_asks_for_configuration(make_ctx: MakeCtx) -> None:
    ctx = make_ctx()
    bot, transport = make(ctx)
    transport.queued.append(
        {"update_id": 7, "message": {"chat": {"id": OWNER}, "voice": {"file_id": "f1"}}}
    )
    bot.poll_once()
    assert "Voice needs configuration" in transport.sent[-1][1]
    assert ctx.driver.calls == []  # type: ignore[attr-defined]


def test_voice_with_stt_is_transcribed_and_run(make_ctx: MakeCtx) -> None:
    bot, transport = make(make_ctx(), FakeTranscriber())
    transport.files["f1"] = b"OGG"
    transport.queued.append(
        {"update_id": 8, "message": {"chat": {"id": OWNER}, "voice": {"file_id": "f1"}}}
    )
    bot.poll_once()
    texts = [t for _, t in transport.sent]
    assert texts[0] == "Heard: Show price history on a listing"
    assert "PR: " in texts[-1]


def test_intake_clarify_question_goes_to_chat_and_answer_continues(make_ctx: MakeCtx) -> None:
    decisions = iter(["clarify", "approve"])

    def script(node: str, prompt: str, n: int) -> LLMResult:
        if node == "intake":
            body = {"decision": next(decisions), "reason": "r", "questions": ["For whom?"]}
            return LLMResult(True, json.dumps(body), 0.01, {}, 1, 1)
        return default_fake(node, 0.01)

    bot, transport = make(make_ctx(script=script))
    transport.queued.append(text_update(1, "make prices better"))
    bot.poll_once()
    assert "For whom?" in transport.sent[-1][1]
    assert OWNER in bot.pending
    transport.queued.append(text_update(2, "Renters comparing listings"))
    bot.poll_once()
    assert OWNER not in bot.pending
    assert "PR: " in transport.sent[-1][1]


def test_intake_reject_replies_in_chat(make_ctx: MakeCtx) -> None:
    def script(node: str, prompt: str, n: int) -> LLMResult:
        body = {"decision": "reject", "reason": "Out of scope: crypto payments", "questions": []}
        return LLMResult(True, json.dumps(body), 0.01, {}, 1, 1)

    bot, transport = make(make_ctx(script=script))
    transport.queued.append(text_update(1, "Accept bitcoin"))
    bot.poll_once()
    assert "Rejected at intake: Out of scope" in transport.sent[-1][1]


def test_escalation_is_reported(make_ctx: MakeCtx) -> None:
    def script(node: str, prompt: str, n: int) -> LLMResult:
        return LLMResult(False, "", error="Failed to authenticate")

    bot, transport = make(make_ctx(script=script))
    transport.queued.append(text_update(1, "Show price history"))
    bot.poll_once()
    assert "Escalated to a human" in transport.sent[-1][1]


def test_env_config_is_required_and_parsed() -> None:
    with pytest.raises(SystemExit):
        make_bot({})
    assert parse_allowed("1, 22,333") == {1, 22, 333}
    assert transcriber_from_env({}) is None
    assert transcriber_from_env({"TURAQ_ORCH_STT_PROVIDER": "openai"}) is None
    assert (
        transcriber_from_env({"TURAQ_ORCH_STT_PROVIDER": "openai", "TURAQ_ORCH_STT_API_KEY": "k"})
        is not None
    )


def test_make_bot_with_fake_driver_and_fake_transport() -> None:
    env = {
        "TURAQ_ORCH_TELEGRAM_TOKEN": "123:abc",
        "TURAQ_ORCH_TELEGRAM_ALLOWED_CHAT_IDS": str(OWNER),
        "TURAQ_ORCH_DRIVER": "fake",
    }
    transport = FakeTransport()
    bot = make_bot(env, transport)
    transport.queued.append(text_update(1, "Show price history on a listing"))
    bot.poll_once()
    assert "Ready for review" in transport.sent[-1][1]


def test_resume_quota_after_restart(make_ctx: MakeCtx) -> None:
    def script(node: str, prompt: str, n: int) -> LLMResult:
        if node == "pm" and n == 2:
            return LLMResult(False, "", error="limit", raw_meta={"quota": True})
        return default_fake(node, 0.01)

    ctx = make_ctx(script=script)
    bot, t = make(ctx)
    bot.handle(text_update(1, "Test"))
    assert "/resume " in t.sent[-1][1]
    rid = t.sent[-1][1].split("/resume ")[1].split()[0]
    assert ctx.store.load(rid).current_node == "pm"
    bot, t = make(ctx)
    bot.allowed.add(222)
    bot.handle(text_update(2, "/resume " + rid, 222))
    assert ctx.store.load(rid).status == "quota_paused"
    bot.handle(text_update(3, "/resume " + rid))
    assert "Ready for review" in t.sent[-1][1]
    bot.handle(text_update(4, "/resume " + rid))
    bot.handle(text_update(5, "/resume ../bad"))
    assert isinstance(ctx.github, FakeGitHub)
    assert len(ctx.github.issues) == len(ctx.github.prs) == 1


def test_clarification_survives_bot_restart(make_ctx: MakeCtx) -> None:
    decisions = iter(["clarify", "approve"])

    def script(node: str, prompt: str, n: int) -> LLMResult:
        if node == "intake":
            return LLMResult(
                True,
                json.dumps(dict(decision=next(decisions), questions=["Which role?"])),
                0.01,
                {},
                1,
                1,
            )
        return default_fake(node, 0.01)

    ctx = make_ctx(script=script)
    bot, transport = make(ctx)
    bot.handle(text_update(1, "Show listings"))
    rid = bot.pending[OWNER].run_id
    bot, transport = make(ctx)
    bot.handle(text_update(2, "/resume " + rid))
    assert "Which role?" in transport.sent[-1][1]
    bot.handle(text_update(3, "Renters"))
    assert "Ready for review" in transport.sent[-1][1]
    assert isinstance(ctx.github, FakeGitHub)
    assert len(ctx.github.issues) == len(ctx.github.prs) == 1


def test_phone_bug_has_correct_label_and_cannot_skip_red(make_ctx: MakeCtx) -> None:
    ctx = make_ctx()
    bot, transport = make(ctx)
    bot.handle(text_update(1, "/bug incorrect total"))
    assert isinstance(ctx.github, FakeGitHub)
    assert "bug" in ctx.github.issues[0]["labels"]  # type: ignore[operator]
    assert not ctx.github.prs
    assert "Escalated" in transport.sent[-1][1]
