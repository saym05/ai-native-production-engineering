"""Operator-confirmed external pilot and aggregate daily acquisition activity."""

from datetime import UTC, date, datetime, timedelta

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Booking, FunnelCount, PilotMember, PriceAlert, User


class Daily(BaseModel):
    day: date
    visits: int = 0
    signups: int = 0
    details: int = 0
    bookings: int = 0


class Pilot(BaseModel):
    member_ids: list[int]
    activated: int
    eligible: int
    returned: int


def utc_day(value: datetime) -> date:
    return value.astimezone(UTC).date() if value.tzinfo else value.date()


def pilot(db: Session, today: date, operator: int) -> Pilot:
    activated = (
        select(Booking.id).where(Booking.renter_id == User.id).exists()
        | select(PriceAlert.id).where(PriceAlert.user_id == User.id).exists()
    )
    rows = db.execute(
        select(PilotMember, User.created_at, activated)
        .join(User, User.id == PilotMember.user_id)
        .where(User.id != operator)
        .order_by(PilotMember.user_id)
    )
    result = Pilot(member_ids=[], activated=0, eligible=0, returned=0)
    for member, created, active in rows:
        result.member_ids.append(member.user_id)
        result.activated += int(active)
        target = utc_day(created) + timedelta(days=7)
        if member.verified_day < target < today:
            result.eligible += 1
            result.returned += int(member.returned)
    return result


def activity(db: Session, start: date, end: date) -> list[Daily]:
    days = {
        start + timedelta(days=i): Daily(day=start + timedelta(days=i))
        for i in range((end - start).days + 1)
    }
    fields = {"visit": "visits", "signup": "signups", "detail": "details", "booking": "bookings"}
    for day, event, count in db.execute(
        select(FunnelCount.day, FunnelCount.event, func.sum(FunnelCount.count))
        .where(FunnelCount.day.between(start, end), FunnelCount.event.in_(list(fields)))
        .group_by(FunnelCount.day, FunnelCount.event)
    ):
        setattr(days[day], fields[event], int(count))
    return list(days.values())
