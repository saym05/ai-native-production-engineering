"""Outbox: rows are written in the request transaction; `deliver_pending` sends them.

Delivery runs in a background task (and can run as a separate worker), so a slow or
failing Telegram never blocks an API request.
"""

import logging
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.integrations import telegram
from app.integrations.resilience import ExternalUnavailable
from app.models import Listing, Notification, PriceAlert, User

log = logging.getLogger("turaq.notifications")
MAX_ATTEMPTS = 5


def enqueue_price_drop(db: Session, listing: Listing, old_total: int, change_id: int) -> int:
    alerts = db.scalars(select(PriceAlert).where(PriceAlert.listing_id == listing.id)).all()
    for a in alerts:
        db.add(
            Notification(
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


def deliver_pending(db: Session, limit: int = 100) -> dict[str, int]:
    stats = {"sent": 0, "skipped": 0, "failed": 0}
    rows = db.scalars(
        select(Notification)
        .where(Notification.sent_at.is_(None), Notification.attempts < MAX_ATTEMPTS)
        .limit(limit)
    ).all()
    for n in rows:
        user = db.get(User, n.user_id)
        if user is None or user.telegram_chat_id is None:
            stats["skipped"] += 1
            continue
        n.attempts += 1
        try:
            telegram.send_message(user.telegram_chat_id, n.payload)
            n.sent_at = datetime.now(UTC)
            stats["sent"] += 1
        except ExternalUnavailable as exc:
            log.warning("notification %s not delivered: %s", n.id, exc)
            stats["failed"] += 1
    db.commit()
    return stats
