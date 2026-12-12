"""Outbox worker: `python -m app.worker`.

Polls the notifications table and delivers what is due. Rows are claimed with
FOR UPDATE SKIP LOCKED, so more than one worker may run. Polling (no LISTEN/NOTIFY) keeps it
compatible with PgBouncer transaction pooling.
"""

import logging
import signal
import threading
from types import FrameType

from sqlalchemy.orm import Session

from app import heartbeat, notifications
from app.config import get_settings
from app.db import get_engine
from app.integrations import telegram
from app.telemetry import setup_logging, setup_otel

log = logging.getLogger("turaq.worker")


def run_once(stop: threading.Event) -> None:
    """One delivery cycle. Without a configured bot the rows wait and no attempt is spent."""
    if not telegram.enabled():
        return
    with Session(get_engine()) as db:
        stats = notifications.deliver_pending(
            db, on_progress=heartbeat.beat, should_stop=stop.is_set
        )
    if any(stats.values()):
        log.info("delivery cycle: %d sent, %d failed", stats["sent"], stats["failed"])


def run(stop: threading.Event, poll_seconds: float) -> None:
    while not stop.is_set():
        heartbeat.beat()
        try:
            run_once(stop)
        except Exception:  # the database may be restarting; the next cycle tries again
            log.exception("delivery cycle failed")
        stop.wait(poll_seconds)


def main() -> None:
    setup_logging()
    setup_otel(None)
    stop = threading.Event()

    def request_stop(signum: int, frame: FrameType | None) -> None:
        stop.set()  # the message being sent is finished and committed first

    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    if not telegram.enabled():
        log.warning("Telegram is not configured: notifications stay pending")
    log.info("worker started")
    run(stop, get_settings().worker_poll_seconds)
    log.info("worker stopped")


if __name__ == "__main__":
    main()
