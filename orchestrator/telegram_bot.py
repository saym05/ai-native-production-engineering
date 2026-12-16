"""Phone-to-dev pipeline (Issue #23): a long-polling Telegram bot in front of the orchestrator.

Configuration comes only from the environment, never from the repository:
  TURAQ_ORCH_TELEGRAM_TOKEN             bot token from @BotFather
  TURAQ_ORCH_TELEGRAM_ALLOWED_CHAT_IDS  comma-separated chat ids allowed to trigger runs
  TURAQ_ORCH_STT_PROVIDER               optional, "openai" enables voice messages
  TURAQ_ORCH_STT_API_KEY                key for the STT provider
  TURAQ_ORCH_DRIVER                     "real" (default) or "fake"

Run: uv run --project orchestrator python -m orchestrator.telegram_bot
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from orchestrator.cli import build_context, new_state
from orchestrator.config import DAILY_MAX_USD, RUNS_DIR, Budgets
from orchestrator.graph import Runner
from orchestrator.state import RunState

API = "https://api.telegram.org"
HELP = (
    "Send a feature request or bug as text (voice works when STT is configured). "
    "First line = title. I validate it, then run PM, eng review, dev and QA, open a PR "
    "and reply with the Issue, PR, test summary and cost. After quota reset: /resume <run_id>."
)


class Transport(Protocol):
    def get_updates(self, offset: int, timeout: int) -> list[dict[str, Any]]: ...
    def send_message(self, chat_id: int, text: str) -> None: ...
    def download_file(self, file_id: str) -> bytes: ...


class HttpTransport:
    def __init__(self, token: str) -> None:
        self.base = f"{API}/bot{token}"
        self.file_base = f"{API}/file/bot{token}"

    def _call(self, method: str, params: dict[str, Any], timeout: int = 70) -> Any:
        data = urllib.parse.urlencode(params).encode()
        req = urllib.request.Request(f"{self.base}/{method}", data=data)  # noqa: S310
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
            body = json.loads(resp.read().decode("utf-8"))
        if not body.get("ok"):
            raise RuntimeError(f"telegram {method} failed: {body.get('description')}")
        return body["result"]

    def get_updates(self, offset: int, timeout: int) -> list[dict[str, Any]]:
        result: list[dict[str, Any]] = self._call(
            "getUpdates", {"offset": offset, "timeout": timeout}, timeout=timeout + 10
        )
        return result

    def send_message(self, chat_id: int, text: str) -> None:
        self._call("sendMessage", {"chat_id": chat_id, "text": text[:4000]})

    def download_file(self, file_id: str) -> bytes:
        info = self._call("getFile", {"file_id": file_id})
        url = f"{self.file_base}/{info['file_path']}"
        with urllib.request.urlopen(url, timeout=60) as resp:  # noqa: S310
            data: bytes = resp.read()
        return data


class Transcriber(Protocol):
    def transcribe(self, audio: bytes, filename: str) -> str: ...


class OpenAITranscriber:
    """OpenAI-compatible /v1/audio/transcriptions (Whisper)."""

    def __init__(self, api_key: str, url: str = "https://api.openai.com/v1/audio/transcriptions"):
        self.api_key = api_key
        self.url = url

    def transcribe(self, audio: bytes, filename: str) -> str:
        boundary = uuid.uuid4().hex
        parts = [
            f'--{boundary}\r\nContent-Disposition: form-data; name="model"\r\n\r\nwhisper-1\r\n',
            f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
            f'filename="{filename}"\r\nContent-Type: audio/ogg\r\n\r\n',
        ]
        body = parts[0].encode() + parts[1].encode() + audio + f"\r\n--{boundary}--\r\n".encode()
        req = urllib.request.Request(  # noqa: S310
            self.url,
            data=body,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": f"multipart/form-data; boundary={boundary}",
            },
        )
        with urllib.request.urlopen(req, timeout=120) as resp:  # noqa: S310
            return str(json.loads(resp.read().decode("utf-8"))["text"])


def transcriber_from_env(env: dict[str, str]) -> Transcriber | None:
    if env.get("TURAQ_ORCH_STT_PROVIDER") == "openai" and env.get("TURAQ_ORCH_STT_API_KEY"):
        return OpenAITranscriber(env["TURAQ_ORCH_STT_API_KEY"])
    return None


def spent_today(runs_dir: Path = RUNS_DIR) -> float:
    """Cost of today's runs (UTC), read from the persisted run states so a restart keeps it."""
    today = datetime.now(UTC).date().isoformat()
    total = 0.0
    for state_file in runs_dir.glob("*.json"):
        data = json.loads(state_file.read_text(encoding="utf-8"))
        if str(data.get("created_at", "")).startswith(today):
            total += float(data.get("totals", {}).get("cost_usd", 0.0))
    return total


def parse_allowed(raw: str) -> set[int]:
    return {int(x) for x in raw.replace(" ", "").split(",") if x}


def format_result(state: RunState) -> str:
    issue = state.issue.get("url", "")
    cost = (
        f"Cost {state.cost_label}, tokens in/out "
        f"{state.totals.input_tokens}/{state.totals.output_tokens}, retries {state.retries}."
    )
    if state.status == "quota_paused":
        return (
            f"Лимит Codex. Этап {state.current_node} приостановлен. "
            f"После сброса лимита отправьте /resume {state.run_id}\nIssue: {issue}\n{cost}"
        )
    if state.status in ("rejected", "awaiting_user"):
        return f"{state.result.get('user_reply', '')}\nIssue: {issue}\n{cost}"
    if state.status == "escalated":
        return f"Escalated to a human: {state.result.get('escalation', '')}\nIssue: {issue}\n{cost}"
    pr = state.result.get("pr", {}).get("url", "")
    prod = state.result.get("prod")
    if state.status == "promoted_to_prod" and isinstance(prod, dict):
        return f"PROD now runs tag {prod['tag']}.\nIssue: {issue}\nPR (merge it): {pr}"
    dev = state.result.get("dev")
    preview = f"{dev['url']}, tag {dev['tag']}" if dev else "nothing was deployed"
    approve = (
        f"\nReply /approve {state.run_id} to promote it to PROD."
        if state.status == "awaiting_human_approval" and dev and dev.get("promotable", True)
        else ""
    )
    return (
        f"Ready for review (not merged).\nIssue: {issue}\nPR: {pr}\n"
        f"Tests: {state.result.get('test_summary', '')}\n"
        f"Red-Team tests: {state.result.get('red_team', {}).get('passed', 'n/a')}\n"
        f"Browser evidence: {state.result.get('browser', {}).get('file', 'n/a')}\n"
        f"Secret scan: {state.result.get('security', {}).get('files_with_leaks', '?')} leaks\n"
        f"{cost}\nDEV preview: {preview}{approve}"
    )


StateFactory = Callable[[str, str], RunState]


class Bot:
    def __init__(
        self,
        transport: Transport,
        allowed: set[int],
        runner: Runner,
        make_state: StateFactory,
        transcriber: Transcriber | None = None,
        spent: Callable[[], float] | None = None,
    ) -> None:
        self.transport = transport
        self.allowed = allowed
        self.runner = runner
        self.make_state = make_state
        self.transcriber = transcriber
        self.spent = spent or spent_today
        self.pending: dict[int, RunState] = {}  # chat id -> run waiting for a clarification
        self.offset = 0

    def reply(self, chat_id: int, text: str) -> None:
        self.transport.send_message(chat_id, text)

    def message_text(self, chat_id: int, msg: dict[str, Any]) -> str | None:
        if "voice" in msg or "audio" in msg:
            if self.transcriber is None:
                self.reply(
                    chat_id,
                    "Voice needs configuration: set TURAQ_ORCH_STT_PROVIDER=openai and "
                    "TURAQ_ORCH_STT_API_KEY on the bot host, or send text.",
                )
                return None
            media = msg.get("voice") or msg["audio"]
            audio = self.transport.download_file(media["file_id"])
            heard = self.transcriber.transcribe(audio, "voice.ogg")
            self.reply(chat_id, f"Heard: {heard}")
            return heard
        raw = msg.get("text")
        return str(raw) if raw else None

    def handle(self, update: dict[str, Any]) -> None:
        msg = update.get("message") or {}
        chat_id = int(msg.get("chat", {}).get("id", 0))
        if not chat_id or msg["chat"].get("type", "private") != "private":
            return  # in a group, every member could start paid runs
        if chat_id not in self.allowed:
            self.reply(chat_id, "This chat is not on the allow-list.")
            return
        text = self.message_text(chat_id, msg)
        if not text or not text.strip():
            return
        if text.strip() in ("/start", "/help"):
            self.reply(chat_id, HELP)
            return
        if text.startswith("/approve"):
            self.approve(chat_id, text.removeprefix("/approve").strip())
            return
        if self.spent() >= DAILY_MAX_USD:
            self.reply(chat_id, f"Daily budget of {DAILY_MAX_USD:.2f} USD is spent. Try tomorrow.")
            return
        self.runner.progress = lambda note: self.reply(chat_id, note)
        self.dispatch(chat_id, text.strip())

    def dispatch(self, chat_id: int, text: str) -> None:
        owner = hashlib.sha256(str(chat_id).encode()).hexdigest()
        if text.startswith("/resume"):
            match = re.fullmatch(r"/resume\s+([0-9A-Za-z_-]{1,90})", text)
            if not match:
                self.reply(chat_id, "Usage: /resume <run_id>")
                return
            try:
                state = self.runner.ctx.store.load(match[1])
            except (ValueError, OSError, TypeError):
                self.reply(chat_id, "No resumable run.")
                return
            if (
                state.request.get("owner_hash") != owner
                or state.status not in ("quota_paused", "awaiting_user")
                or state.run_id != match[1]
                or state.driver != self.make_state("", "").driver
                or chat_id in self.pending
            ):
                self.reply(chat_id, "No resumable run.")
                return
            if state.status == "awaiting_user":
                self.pending[chat_id] = state
                self.reply(chat_id, format_result(state))
                return
            state = self.runner.resume(state)
        else:
            state = self.start_or_answer(chat_id, text, owner)
        if state.status == "awaiting_user":
            self.pending[chat_id] = state
            self.reply(chat_id, f"After a restart use /resume {state.run_id}")
        self.reply(chat_id, format_result(state))

    def start_or_answer(self, chat_id: int, text: str, owner: str) -> RunState:
        waiting = self.pending.pop(chat_id, None)
        if waiting is not None:
            self.reply(chat_id, "Thanks, re-running intake with your answer.")
            state = self.runner.answer(waiting, text)
        else:
            title = text.strip().splitlines()[0][:80]
            self.reply(chat_id, f"Got it: {title}. Running intake (necessity check) first.")
            state = self.make_state(title, text)
            if text.lower().startswith(("/bug ", "bug:", "ошибка:")):
                state.request["labels"] = ["bug"]
            state.request["owner_hash"] = owner
            state = self.runner.run(state)
        return state

    def approve(self, chat_id: int, run_id: str) -> None:
        """The human gate from the phone. Only an allow-listed private chat reaches this."""
        if not re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z_-]{0,80}", run_id):
            self.reply(chat_id, "Usage: /approve <run id>")
            return
        try:
            state = self.runner.approve(self.runner.ctx.store.load(run_id), f"telegram:{chat_id}")
        except (OSError, ValueError) as exc:
            self.reply(chat_id, f"Cannot approve: {exc}")
            return
        self.reply(chat_id, format_result(state))

    def poll_once(self, timeout: int = 50) -> int:
        updates = self.transport.get_updates(self.offset, timeout)
        for update in updates:
            self.offset = max(self.offset, int(update["update_id"]) + 1)
            self.handle(update)
        return len(updates)


def make_bot(env: dict[str, str], transport: Transport | None = None) -> Bot:
    token = env.get("TURAQ_ORCH_TELEGRAM_TOKEN", "")
    allowed = parse_allowed(env.get("TURAQ_ORCH_TELEGRAM_ALLOWED_CHAT_IDS", ""))
    if not token or not allowed:
        raise SystemExit(
            "Set TURAQ_ORCH_TELEGRAM_TOKEN and TURAQ_ORCH_TELEGRAM_ALLOWED_CHAT_IDS "
            "(see docs/agents/PHONE.md)."
        )
    driver = env.get("TURAQ_ORCH_DRIVER", "real")
    ctx = build_context(driver)
    budget = Budgets().max_total_usd

    def make_state(title: str, body: str) -> RunState:
        return new_state(title, body, "phone", [], driver, budget)

    return Bot(
        transport or HttpTransport(token),
        allowed,
        Runner(ctx),
        make_state,
        transcriber_from_env(env),
    )


def main() -> int:
    bot = make_bot(dict(os.environ))
    sys.stdout.write(f"polling; allowed chats: {len(bot.allowed)}\n")
    while True:
        try:
            bot.poll_once()
        except (OSError, RuntimeError) as exc:  # network blips must not kill the bot
            sys.stderr.write(f"poll error: {exc}\n")
            time.sleep(5)


if __name__ == "__main__":
    raise SystemExit(main())
