"""Two-sided reviews of a completed viewing."""

from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app import lifecycle
from app.models import Booking, BookingStatus, Review, Side
from app.routers.bookings import TRANSITION_ERRORS, load_party
from app.schemas import Problem, ReviewIn, ReviewOut, ReviewsOut
from app.security import DB, CurrentUser

router = APIRouter(prefix="/api/v1", tags=["reviews"])


def _view(db: DB, b: Booking, side: Side) -> ReviewsOut:
    now = datetime.now(UTC)
    rows = db.scalars(select(Review).where(Review.booking_id == b.id)).all()
    by_side = {r.author_side: ReviewOut.model_validate(r) for r in rows}
    mine = by_side.pop(side, None)
    theirs = next(iter(by_side.values()), None)
    done = b.completed_at
    if done is None:
        return ReviewsOut(
            booking_id=b.id, mine=None, theirs=None, can_review=False, window_ends_at=None
        )
    return ReviewsOut(
        booking_id=b.id,
        mine=mine,
        theirs=theirs if lifecycle.reviews_revealed(len(rows), done, now) else None,
        can_review=mine is None and lifecycle.review_window_open(done, now),
        window_ends_at=done + lifecycle.REVIEW_WINDOW,
    )


@router.get(
    "/bookings/{booking_id}/reviews",
    response_model=ReviewsOut,
    responses={404: {"model": Problem}},
    operation_id="getReviews",
)
def get_reviews(booking_id: int, user: CurrentUser, db: DB) -> ReviewsOut:
    b, side, _ = load_party(db, booking_id, user)
    return _view(db, b, side)


@router.post(
    "/bookings/{booking_id}/reviews",
    status_code=201,
    response_model=ReviewsOut,
    responses=TRANSITION_ERRORS,
    operation_id="createReview",
)
def create_review(booking_id: int, body: ReviewIn, user: CurrentUser, db: DB) -> ReviewsOut:
    # The booking lock serialises two submissions from the same side.
    b, side, _ = load_party(db, booking_id, user, lock=True)
    if b.status != BookingStatus.completed or b.completed_at is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Only a completed viewing can be reviewed")
    if not lifecycle.review_window_open(b.completed_at, datetime.now(UTC)):
        raise HTTPException(status.HTTP_409_CONFLICT, "The review window has closed")
    if db.scalar(select(Review.id).where(Review.booking_id == b.id, Review.author_side == side)):
        raise HTTPException(status.HTTP_409_CONFLICT, "You have already reviewed this viewing")
    db.add(Review(booking_id=b.id, author_side=side, rating=body.rating, text=body.text))
    db.commit()
    return _view(db, b, side)
