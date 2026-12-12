from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, status

from app import funnel
from app.schemas import FunnelEventIn, Problem
from app.security import DB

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
