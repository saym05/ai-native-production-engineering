from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models import Booking, BookingStatus, Listing, ListingStatus, ViewingSlot
from app.schemas import BookingOut, Problem
from app.security import DB, CurrentUser, Renter

router = APIRouter(prefix="/api/v1", tags=["bookings"])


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


@router.post(
    "/bookings/{booking_id}/cancel",
    response_model=BookingOut,
    responses={404: {"model": Problem}},
    operation_id="cancelBooking",
)
def cancel(booking_id: int, user: CurrentUser, db: DB) -> BookingOut:
    b = db.get(Booking, booking_id)
    if b is None or b.renter_id != user.id:  # 404 for others' bookings: no existence leak
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Booking not found")
    b.status = BookingStatus.cancelled
    db.commit()
    return out(b)
