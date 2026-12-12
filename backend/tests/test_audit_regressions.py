"""Regressions from the security and QA audit (docs/security/AUDIT.md)."""

import logging
import re
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import notifications, telemetry
from app.db import get_engine
from app.models import Notification, Role, User
from tests.conftest import auth_headers

BOT_TOKEN = "123456:not-a-real-token"  # noqa: S105
REPO_ROOT = Path(__file__).resolve().parents[2]


def test_outbound_urls_with_secrets_are_not_logged(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json={"ok": True}))
    with httpx.Client(transport=transport) as client:
        client.post(f"https://telegram.invalid/bot{BOT_TOKEN}/sendMessage")
    assert BOT_TOKEN not in caplog.text


class _Ok(BaseHTTPRequestHandler):
    def do_POST(self) -> None:  # noqa: N802
        self.send_response(200)
        self.send_header("content-length", "0")
        self.end_headers()

    def log_message(self, *args: object) -> None:
        pass


@pytest.fixture
def local_server() -> Iterator[str]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Ok)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    server.server_close()


def test_bot_token_is_not_exported_in_trace_spans(local_server: str) -> None:
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    telemetry.instrument_httpx(tracer_provider=provider)
    try:
        with httpx.Client() as client:
            client.post(f"{local_server}/bot{BOT_TOKEN}/sendMessage")
    finally:
        HTTPXClientInstrumentor().uninstrument()
    (span,) = exporter.get_finished_spans()
    exported = f"{span.name} {dict(span.attributes or {})}"
    assert BOT_TOKEN not in exported
    assert "sendMessage" in exported  # the call is still traceable


def test_unlinked_recipients_do_not_block_the_outbox(monkeypatch: pytest.MonkeyPatch) -> None:
    sent: list[int] = []
    monkeypatch.setattr(
        notifications.telegram, "send_message", lambda chat_id, text: sent.append(chat_id)
    )
    with Session(get_engine()) as db:
        unlinked = User(
            email="a@example.com", password_hash="x", display_name="a", role=Role.renter
        )
        linked = User(
            email="b@example.com",
            password_hash="x",
            display_name="b",
            role=Role.renter,
            telegram_chat_id=42,
        )
        db.add_all([unlinked, linked])
        db.flush()
        for n, user in enumerate([unlinked] * 3 + [linked]):
            db.add(
                Notification(
                    user_id=user.id, kind="price_drop", payload="p", idempotency_key=f"k{n}"
                )
            )
            db.flush()
        db.commit()
        notifications.deliver_pending(db, limit=2)
        assert sent == [42]
        waiting = db.scalars(select(Notification).where(Notification.sent_at.is_(None))).all()
        assert len(waiting) == 3  # kept for when the user links a chat


def test_a_notification_being_delivered_is_not_sent_twice(monkeypatch: pytest.MonkeyPatch) -> None:
    """Two price changes start two background deliveries that overlap."""
    sent: list[int] = []

    def send(chat_id: int, text: str) -> None:
        sent.append(chat_id)
        if len(sent) == 1:  # a second worker runs while the first is still sending
            with Session(get_engine()) as other:
                notifications.deliver_pending(other)

    monkeypatch.setattr(notifications.telegram, "send_message", send)
    with Session(get_engine()) as db:
        user = User(
            email="c@example.com",
            password_hash="x",
            display_name="c",
            role=Role.renter,
            telegram_chat_id=7,
        )
        db.add(user)
        db.flush()
        db.add(Notification(user_id=user.id, kind="price_drop", payload="p", idempotency_key="k"))
        db.commit()
        notifications.deliver_pending(db)
    assert sent == [7]


def test_slot_without_a_timezone_is_a_validation_error(client: TestClient) -> None:
    lister = auth_headers(client, "tz-lister@example.com", "lister")
    listing = client.post(
        "/api/v1/listings",
        headers=lister,
        json={"title": "Flat", "city": "Almaty", "address": "Abai 1", "rooms": 1, "rent_kzt": 1000},
    ).json()
    r = client.post(
        f"/api/v1/listings/{listing['id']}/slots",
        headers=lister,
        json={"starts_at": "2030-01-01T10:00:00", "ends_at": "2030-01-01T11:00:00"},
    )
    assert r.status_code == 422, r.text


def test_third_party_actions_are_pinned_to_a_commit() -> None:
    unpinned = []
    for workflow in sorted((REPO_ROOT / ".github" / "workflows").glob("*.yml")):
        for ref in re.findall(r"uses:\s*(\S+)", workflow.read_text(encoding="utf-8")):
            owner = ref.split("/")[0]
            if owner not in ("actions", "github") and not re.search(r"@[0-9a-f]{40}$", ref):
                unpinned.append(f"{workflow.name}: {ref}")
    assert unpinned == []
