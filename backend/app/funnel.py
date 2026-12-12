"""First-party product funnel (see docs/product/GROWTH.md).

The browser reports each step at most once per tab session, so a count means "tab sessions that
reached the step". Only counters are stored.
"""

import threading
import time
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import FunnelCount, PriceAlert, Role, User


class RateLimiter:
    """Fixed one-minute window shared by all callers, so that no client address is kept."""

    def __init__(self, per_minute: int) -> None:
        self.per_minute = per_minute
        self._lock = threading.Lock()
        self.reset()

    def reset(self) -> None:
        self._window, self._used = 0, 0

    def allow(self) -> bool:
        window = int(time.monotonic() // 60)
        with self._lock:
            if window != self._window:
                self._window, self._used = window, 0
            self._used += 1
            return self._used <= self.per_minute


limiter = RateLimiter(get_settings().funnel_events_per_minute)


def record(db: Session, day: date, event: str, source: str, medium: str, campaign: str) -> None:
    stmt = insert(FunnelCount).values(
        day=day, event=event, source=source, medium=medium, campaign=campaign, count=1
    )
    db.execute(
        stmt.on_conflict_do_update(
            index_elements=["day", "event", "source", "medium", "campaign"],
            set_={"count": FunnelCount.count + 1},
        )
    )
    db.commit()


@dataclass(frozen=True)
class FunnelReport:
    steps: dict[str, dict[str, int]]  # source -> event -> count
    first_visits_in_mature_cohorts: int
    returned_d7: int
    renters_d7: int
    renters_d7_with_alert: int


def report(db: Session, start: date, end: date) -> FunnelReport:
    in_range = FunnelCount.day.between(start, end)
    steps: dict[str, dict[str, int]] = {}
    for source, event, total in db.execute(
        select(FunnelCount.source, FunnelCount.event, func.sum(FunnelCount.count))
        .where(in_range)
        .group_by(FunnelCount.source, FunnelCount.event)
    ):
        steps.setdefault(source, {})[event] = int(total)

    # A first visit can be answered by a return 7 to 13 days later, so only cohorts at least
    # 14 days old have had their whole chance; younger ones would understate retention.
    mature = min(end, datetime.now(UTC).date() - timedelta(days=14))

    def cohort_total(event: str) -> int:
        q = select(func.coalesce(func.sum(FunnelCount.count), 0)).where(
            FunnelCount.event == event, FunnelCount.day.between(start, mature)
        )
        return int(db.scalar(q) or 0)

    # PRD: "Day-7 retention of renters with an active alert", from account data we already hold.
    old_renters = select(User.id).where(
        User.role == Role.renter, User.created_at <= datetime.now(UTC) - timedelta(days=7)
    )
    renters = db.scalar(select(func.count()).select_from(old_renters.subquery())) or 0
    watching = db.scalar(
        select(func.count(func.distinct(PriceAlert.user_id))).where(
            PriceAlert.user_id.in_(old_renters)
        )
    )
    return FunnelReport(
        steps=steps,
        first_visits_in_mature_cohorts=cohort_total("first_visit"),
        returned_d7=cohort_total("return_d7"),
        renters_d7=renters,
        renters_d7_with_alert=watching or 0,
    )
