from datetime import UTC, date, datetime, timedelta
from typing import Literal

from fastapi import APIRouter, HTTPException, Response, status
from pydantic import BaseModel
from sqlalchemy import func, select

from app import funnel
from app.config import get_settings
from app.models import PilotMember, User
from app.pilot import Daily, Pilot, activity, pilot, utc_day
from app.schemas import FunnelEventIn, Problem
from app.security import DB, CurrentUser

router = APIRouter(prefix="/api/v1", tags=["analytics"])


@router.post(
    "/events",
    status_code=204,
    responses={429: {"model": Problem}},
    operation_id="recordFunnelEvent",
)
def record_event(body: FunnelEventIn, db: DB) -> None:
    """Anonymous funnel counter. No cookie, token or identifier is read or stored."""
    if not funnel.limiter.allow():
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many events")
    today = datetime.now(UTC).date()
    day = today
    if body.cohort is not None:  # return_d7 is counted on the day of the first visit
        if not 7 <= (today - body.cohort).days <= 13:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT, "cohort must be 7 to 13 days ago"
            )
        day = body.cohort
    funnel.record(db, day, body.event, body.utm_source, body.utm_medium, body.utm_campaign)


class AnalyticsOut(BaseModel):
    start: date
    end: date
    daily: list[Daily]
    external: Pilot
    accounts_created: int
    funnel: funnel.FunnelReport


@router.get(
    "/admin/analytics",
    operation_id="getAnalytics",
    response_model=AnalyticsOut,
    responses={401: {"model": Problem}, 403: {"model": Problem}},
)
def analytics(
    user: CurrentUser, db: DB, response: Response, days: Literal["7", "30", "90"] = "30"
) -> AnalyticsOut:
    """Aggregate metrics for the configured operator only. Dates are inclusive in UTC."""
    if user.id != get_settings().analytics_user_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Analytics access required")
    response.headers["Cache-Control"] = "private, no-store"
    today = datetime.now(UTC).date()
    start = today - timedelta(days=int(days) - 1)
    accounts = db.scalar(
        select(func.count(User.id)).where(
            User.created_at >= datetime.combine(start, datetime.min.time(), UTC),
            User.created_at < datetime.combine(today + timedelta(days=1), datetime.min.time(), UTC),
        )
    )
    return AnalyticsOut(
        start=start,
        end=today,
        daily=activity(db, start, today),
        external=pilot(db, today, user.id),
        accounts_created=accounts or 0,
        funnel=funnel.report(db, start, today),
    )


class Verification(BaseModel):
    account_id: int
    confirmed: bool


@router.put(
    "/admin/analytics/member",
    operation_id="verifyExternalMember",
    response_model=Verification,
    responses={401: {"model": Problem}, 403: {"model": Problem}, 404: {"model": Problem}},
)
def verify_member(body: Verification, user: CurrentUser, db: DB) -> Verification:
    if user.id != get_settings().analytics_user_id:
        raise HTTPException(403, "Analytics access required")
    if not 0 < body.account_id <= 2147483647 or user.id == body.account_id:
        raise HTTPException(404, "Account unavailable")
    target = db.scalar(select(User).where(User.id == body.account_id).with_for_update())
    if target is None or target.email.lower().endswith(".invalid"):
        raise HTTPException(404, "Account unavailable")
    row = db.get(PilotMember, body.account_id)
    if body.confirmed and row is None:
        db.add(PilotMember(user_id=body.account_id, verified_day=datetime.now(UTC).date()))
    elif not body.confirmed and row is not None:
        db.delete(row)
    db.commit()
    return body


@router.post(
    "/pilot/return",
    operation_id="recordPilotReturn",
    status_code=204,
    responses={401: {"model": Problem}},
)
def record_return(user: CurrentUser, db: DB) -> None:
    """Only the current account can set its own D7 flag within the UTC day."""
    today = datetime.now(UTC).date()
    if today != utc_day(user.created_at) + timedelta(days=7):
        return
    row = db.get(PilotMember, user.id, with_for_update=True)
    if row and row.verified_day < today and not row.returned:
        row.returned = True
        db.commit()
