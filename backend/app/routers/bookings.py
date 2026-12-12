from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import contains_eager

from app import lifecycle
from app.models import Booking, BookingStatus, Listing, ListingStatus, Side, User, ViewingSlot
from app.schemas import BookingOut, Problem
from app.security import DB, CurrentUser, Renter

router = APIRouter(prefix="/api/v1", tags=["bookings"])
MAX_UPCOMING_PER_LISTING = 2  # one renter must not be able to take the whole calendar


TRANSITION_ERRORS: dict[int | str, dict[str, Any]] = {
    403: {"model": Problem},
    404: {"model": Problem},
    409: {"model": Problem},
}


def out(b: Booking, side: Side) -> BookingOut:
    return BookingOut(
        id=b.id,
        slot_id=b.slot_id,
        listing_id=b.slot.listing_id,
        starts_at=b.slot.starts_at,
        status=b.status,
        created_at=b.created_at,
        completed_at=b.completed_at,
        side=side,
        allowed_actions=lifecycle.allowed_actions(
            b.status, side, b.slot.starts_at, datetime.now(UTC)
        ),
    )


def load_party(
    db: DB, booking_id: int, user: User, *, lock: bool = False
) -> tuple[Booking, Side, Listing]:
    """The booking and the caller's side of it; 404 for anyone else so bookings are not revealed.

    With `lock`, the booking row stays locked until commit, so two transitions cannot both pass.
    """
    q = select(Booking).where(Booking.id == booking_id)
    if lock:
        q = q.with_for_update().execution_options(populate_existing=True)
    b = db.scalar(q)
    listing = None if b is None else db.get(Listing, b.slot.listing_id)
    if b is None or listing is None or user.id not in (b.renter_id, listing.owner_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Booking not found")
    return b, Side.renter if user.id == b.renter_id else Side.lister, listing


@router.post(
    "/slots/{slot_id}/bookings",
    status_code=201,
    response_model=BookingOut,
    responses={404: {"model": Problem}, 409: {"model": Problem}, 403: {"model": Problem}},
    operation_id="bookSlot",
)
def book(slot_id: int, user: Renter, db: DB) -> BookingOut:
    slot = db.get(ViewingSlot, slot_id)
    if slot is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Slot not found")
    if slot.starts_at <= datetime.now(UTC):
        raise HTTPException(status.HTTP_409_CONFLICT, "Slot is in the past")
    listing = db.get(Listing, slot.listing_id)
    if listing is None or listing.status == ListingStatus.archived:
        raise HTTPException(status.HTTP_409_CONFLICT, "Listing is archived")
    # Lock the renter's row so parallel requests cannot both pass the count.
    db.execute(select(User.id).where(User.id == user.id).with_for_update())
    held = db.scalar(
        select(func.count(Booking.id))
        .join(ViewingSlot)
        .where(
            Booking.renter_id == user.id,
            Booking.status == BookingStatus.confirmed,
            ViewingSlot.listing_id == slot.listing_id,
            ViewingSlot.starts_at > datetime.now(UTC),
        )
    )
    if (held or 0) >= MAX_UPCOMING_PER_LISTING:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "You already hold two viewings for this listing"
        )
    booking = Booking(slot_id=slot.id, renter_id=user.id)
    db.add(booking)
    try:
        db.commit()  # partial unique index rejects a second confirmed booking
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Slot already booked") from None
    return out(booking, Side.renter)


@router.get("/me/bookings", response_model=list[BookingOut], operation_id="listMyBookings")
def mine(user: CurrentUser, db: DB) -> list[BookingOut]:
    """Viewings the caller booked, and viewings booked on the caller's listings."""
    rows = db.scalars(
        select(Booking)
        .join(Booking.slot)
        .join(Listing, Listing.id == ViewingSlot.listing_id)
        .where(or_(Booking.renter_id == user.id, Listing.owner_id == user.id))
        .options(contains_eager(Booking.slot))
        .order_by(Booking.created_at.desc())
    ).all()
    return [out(b, Side.renter if b.renter_id == user.id else Side.lister) for b in rows]


@router.get(
    "/bookings/{booking_id}",
    response_model=BookingOut,
    responses={404: {"model": Problem}},
    operation_id="getBooking",
)
def get_one(booking_id: int, user: CurrentUser, db: DB) -> BookingOut:
    b, side, _ = load_party(db, booking_id, user)
    return out(b, side)


def _move(db: DB, booking_id: int, user: User, action: lifecycle.BookingAction) -> BookingOut:
    b, side, _ = load_party(db, booking_id, user, lock=True)
    now = datetime.now(UTC)
    try:
        b.status = lifecycle.transition(b.status, action, side, b.slot.starts_at, now)
    except lifecycle.WrongParty as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc)) from None
    except lifecycle.IllegalTransition as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from None
    if b.status == BookingStatus.completed:
        b.completed_at = now
    db.commit()
    return out(b, side)


@router.post(
    "/bookings/{booking_id}/cancel",
    response_model=BookingOut,
    responses=TRANSITION_ERRORS,
    operation_id="cancelBooking",
)
def cancel(booking_id: int, user: CurrentUser, db: DB) -> BookingOut:
    return _move(db, booking_id, user, lifecycle.BookingAction.cancel)


@router.post(
    "/bookings/{booking_id}/complete",
    response_model=BookingOut,
    responses=TRANSITION_ERRORS,
    operation_id="completeBooking",
)
def complete(booking_id: int, user: CurrentUser, db: DB) -> BookingOut:
    return _move(db, booking_id, user, lifecycle.BookingAction.complete)


@router.post(
    "/bookings/{booking_id}/no-show",
    response_model=BookingOut,
    responses=TRANSITION_ERRORS,
    operation_id="markNoShow",
)
def no_show(booking_id: int, user: CurrentUser, db: DB) -> BookingOut:
    return _move(db, booking_id, user, lifecycle.BookingAction.no_show)
