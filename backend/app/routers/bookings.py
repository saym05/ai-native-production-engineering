from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.models import Booking, BookingStatus, Listing, ListingStatus, User, ViewingSlot
from app.schemas import BookingOut, Problem
from app.security import DB, CurrentUser, Renter

router = APIRouter(prefix="/api/v1", tags=["bookings"])
MAX_UPCOMING_PER_LISTING = 2  # one renter must not be able to take the whole calendar


def out(b: Booking) -> BookingOut:
    return BookingOut(
        id=b.id,
        slot_id=b.slot_id,
        listing_id=b.slot.listing_id,
        starts_at=b.slot.starts_at,
        status=b.status,
        created_at=b.created_at,
    )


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
    return out(booking)


@router.get("/me/bookings", response_model=list[BookingOut], operation_id="listMyBookings")
def mine(user: CurrentUser, db: DB) -> list[BookingOut]:
    rows = db.scalars(
        select(Booking).where(Booking.renter_id == user.id).order_by(Booking.created_at.desc())
    ).all()
    return [out(b) for b in rows]


def _owner_id(db: DB, b: Booking) -> int | None:
    listing = db.get(Listing, b.slot.listing_id)
    return None if listing is None else listing.owner_id


@router.post(
    "/bookings/{booking_id}/cancel",
    response_model=BookingOut,
    responses={404: {"model": Problem}},
    operation_id="cancelBooking",
)
def cancel(booking_id: int, user: CurrentUser, db: DB) -> BookingOut:
    b = db.get(Booking, booking_id)
    # The renter or the listing's owner; 404 for anyone else so bookings are not revealed.
    if b is None or user.id not in (b.renter_id, _owner_id(db, b)):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Booking not found")
    b.status = BookingStatus.cancelled
    db.commit()
    return out(b)
