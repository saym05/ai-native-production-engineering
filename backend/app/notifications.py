"""Outbox: rows are written in the request transaction; `deliver_pending` sends them.

Delivery runs only in the worker process (app/worker.py), so a slow or failing Telegram never
touches an API request. Delivery is at least once.
"""

import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from opentelemetry import trace
from opentelemetry.context import Context
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.integrations import telegram
from app.models import Listing, Notification, PriceAlert, User

log = logging.getLogger("turaq.notifications")
tracer = trace.get_tracer(__name__)
propagator = TraceContextTextMapPropagator()
MAX_ATTEMPTS = 5
RETRY_BASE = timedelta(seconds=30)


def enqueue_price_drop(db: Session, listing: Listing, old_total: int, change_id: int) -> int:
    alerts = db.scalars(select(PriceAlert).where(PriceAlert.listing_id == listing.id)).all()
    carrier: dict[str, str] = {}
    propagator.inject(carrier)
    for a in alerts:
        db.add(
            Notification(
                traceparent=carrier.get("traceparent"),
                user_id=a.user_id,
                kind="price_drop",
                payload=(
                    f"Price drop: {listing.title} ({listing.city}). Monthly total "
                    f"{old_total:,} to {listing.monthly_total_kzt:,} KZT."
                ),
                idempotency_key=f"price_drop:{change_id}:{a.user_id}",
            )
        )
    return len(alerts)


def retry_delay(attempts: int) -> timedelta:
    """30 s after the first failure, doubling each time."""
    return RETRY_BASE * (1 << (attempts - 1))


def _claim_next(db: Session, now: datetime) -> tuple[Notification, int] | None:
    # Rows for users without a linked chat stay pending and must not block the queue. A locked
    # row belongs to another worker; skipping it avoids sending twice.
    found = db.execute(
        select(Notification, User.telegram_chat_id)
        .join(User, User.id == Notification.user_id)
        .where(
            Notification.sent_at.is_(None),
            Notification.attempts < MAX_ATTEMPTS,
            or_(Notification.next_attempt_at.is_(None), Notification.next_attempt_at <= now),
            User.telegram_chat_id.is_not(None),
        )
        .order_by(Notification.id)
        .limit(1)
        .with_for_update(skip_locked=True, of=Notification)
    ).first()
    return None if found is None else (found[0], found[1])


def _attempt(n: Notification, chat_id: int, now: datetime) -> bool:
    n.attempts += 1
    try:
        telegram.send_message(chat_id, n.payload)
    except Exception as exc:  # any failure uses up an attempt, or one bad row would block all
        # Only the type: an error message could quote the request.
        log.warning("notification %s not delivered: %s", n.id, type(exc).__name__)
        if n.attempts >= MAX_ATTEMPTS:
            n.next_attempt_at = None
            log.error("notification %s given up after %d attempts", n.id, n.attempts)
        else:
            n.next_attempt_at = now + retry_delay(n.attempts)
        return False
    n.sent_at, n.next_attempt_at = datetime.now(UTC), None
    return True


def deliver_pending(
    db: Session,
    limit: int = 100,
    *,
    now: datetime | None = None,
    on_progress: Callable[[], None] = lambda: None,
    should_stop: Callable[[], bool] = lambda: False,
) -> dict[str, int]:
    """Send what is due, one row per transaction: a crash can repeat at most one message."""
    stats = {"sent": 0, "failed": 0}
    for _ in range(limit):
        at = now or datetime.now(UTC)
        claimed = None if should_stop() else _claim_next(db, at)
        if claimed is None:
            break
        notification, chat = claimed
        # Only W3C traceparent crosses the queue. No baggage, trace state or request fields.
        parent = propagator.extract(
            {"traceparent": notification.traceparent or ""}, context=Context()
        )
        with tracer.start_as_current_span(
            "outbox.deliver",
            context=parent,
            kind=trace.SpanKind.CONSUMER,
            record_exception=False,
            set_status_on_exception=False,
        ) as span:
            ok = _attempt(notification, chat, at)
            span.set_attribute("outbox.attempt", notification.attempts)
            if not ok:
                span.set_status(trace.StatusCode.ERROR)
            stats["sent" if ok else "failed"] += 1
            db.commit()
        on_progress()
    db.commit()
    return stats
