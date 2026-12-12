"""The outbox worker (app/worker.py): retries with backoff, an attempt limit, no double sends."""

import os
import threading
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import heartbeat, notifications, worker
from app.db import get_engine
from app.integrations.resilience import ExternalUnavailable
from app.models import Notification, Role, User
from tests.helpers import Headers, make_listing

NOW = datetime(2030, 1, 1, tzinfo=UTC)


def queue(count: int) -> None:
    with Session(get_engine()) as db:
        user = User(
            email="w@example.com",
            password_hash="x",
            display_name="w",
            role=Role.renter,
            telegram_chat_id=7,
        )
        db.add(user)
        db.flush()
        for n in range(count):
            db.add(
                Notification(
                    user_id=user.id, kind="price_drop", payload=f"p{n}", idempotency_key=f"w{n}"
                )
            )
        db.commit()


def row() -> Notification:
    with Session(get_engine()) as db:
        return db.scalars(select(Notification)).one()


def deliver(at: datetime) -> dict[str, int]:
    with Session(get_engine()) as db:
        return notifications.deliver_pending(db, now=at)


def unavailable(chat_id: int, text: str) -> None:
    raise ExternalUnavailable("telegram: down")


def test_failures_back_off_and_stop_at_the_attempt_limit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(notifications.telegram, "send_message", unavailable)
    queue(1)
    at = NOW
    for attempt, wait in enumerate((30, 60, 120, 240), start=1):
        assert deliver(at) == {"sent": 0, "failed": 1}
        assert (row().attempts, row().next_attempt_at) == (attempt, at + timedelta(seconds=wait))
        assert deliver(at + timedelta(seconds=wait - 1)) == {"sent": 0, "failed": 0}
        at += timedelta(seconds=wait)
    assert deliver(at) == {"sent": 0, "failed": 1}
    assert (row().attempts, row().next_attempt_at, row().sent_at) == (5, None, None)
    assert deliver(at + timedelta(days=1)) == {"sent": 0, "failed": 0}


def test_an_unexpected_error_counts_as_an_attempt_and_does_not_stop_the_batch(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sent: list[str] = []

    def send(chat_id: int, text: str) -> None:
        if text == "p0":
            raise ValueError("bug")
        sent.append(text)

    monkeypatch.setattr(notifications.telegram, "send_message", send)
    queue(2)
    assert deliver(NOW) == {"sent": 1, "failed": 1}
    assert sent == ["p1"]


def test_two_workers_send_every_message_exactly_once(monkeypatch: pytest.MonkeyPatch) -> None:
    sent: list[str] = []

    def send(chat_id: int, text: str) -> None:
        time.sleep(0.01)  # keep both workers in flight together
        sent.append(text)

    monkeypatch.setattr(notifications.telegram, "send_message", send)
    queue(20)
    threads = [threading.Thread(target=deliver, args=(NOW,)) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(sent) == sorted(f"p{n}" for n in range(20))


def test_a_price_change_request_only_writes_the_outbox(
    client: TestClient, lister: Headers, renter: Headers, monkeypatch: pytest.MonkeyPatch
) -> None:
    sent: list[int] = []
    monkeypatch.setattr(
        notifications.telegram, "send_message", lambda chat_id, text: sent.append(chat_id)
    )
    listing = make_listing(client, lister)
    client.post(f"/api/v1/listings/{listing}/alerts", headers=renter)
    with Session(get_engine()) as db:
        db.scalars(select(User).where(User.role == Role.renter)).one().telegram_chat_id = 9
        db.commit()
    client.patch(f"/api/v1/listings/{listing}", json={"rent_kzt": 150_000}, headers=lister)
    assert sent == [] and row().sent_at is None
    monkeypatch.setattr(worker.telegram, "enabled", lambda: True)
    worker.run_once(threading.Event())
    assert sent == [9] and row().sent_at is not None


def test_rows_wait_while_telegram_is_not_configured() -> None:
    queue(1)
    worker.run_once(threading.Event())  # external APIs are disabled in tests
    assert row().attempts == 0


def test_the_loop_survives_a_failing_cycle_and_stops_on_request(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("TURAQ_WORKER_HEARTBEAT", str(tmp_path / "beat"))
    stop = threading.Event()
    cycles: list[int] = []

    def cycle(event: threading.Event) -> None:
        cycles.append(1)
        if len(cycles) == 2:
            event.set()
        raise RuntimeError("database gone")

    monkeypatch.setattr(worker, "run_once", cycle)
    worker.run(stop, poll_seconds=0)
    assert len(cycles) == 2 and heartbeat.alive()


def test_a_stale_or_missing_heartbeat_is_not_alive(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    beat = tmp_path / "beat"
    monkeypatch.setenv("TURAQ_WORKER_HEARTBEAT", str(beat))
    assert not heartbeat.alive()
    heartbeat.beat()
    assert heartbeat.alive()
    old = time.time() - heartbeat.MAX_AGE_SECONDS - 1
    os.utime(beat, (old, old))
    assert not heartbeat.alive()
