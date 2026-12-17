"""ORM models. See docs/specs/DATA_MODEL.md."""

import enum
from datetime import UTC, date, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def now() -> datetime:
    return datetime.now(UTC)


class Role(enum.StrEnum):
    renter = "renter"
    lister = "lister"


class ListingStatus(enum.StrEnum):
    active = "active"
    archived = "archived"


class BookingStatus(enum.StrEnum):
    confirmed = "confirmed"
    cancelled = "cancelled"
    completed = "completed"
    no_show = "no_show"


class Side(enum.StrEnum):
    """The two parties of a booking."""

    renter = "renter"
    lister = "lister"


class DepositState(enum.StrEnum):
    initiated = "initiated"
    held = "held"
    released_to_lister = "released_to_lister"
    refunded_to_renter = "refunded_to_renter"
    disputed = "disputed"
    resolved = "resolved"


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    google_sub: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)
    display_name: Mapped[str] = mapped_column(String(80))
    role: Mapped[Role] = mapped_column(Enum(Role, name="user_role"))
    telegram_chat_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    telegram_link_code: Mapped[str | None] = mapped_column(String(32), unique=True, nullable=True)
    # Raised by a password reset, which ends every session issued before it.
    session_version: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class PasswordReset(Base):
    __tablename__ = "password_resets"
    __table_args__ = (UniqueConstraint("token_hash", name="uq_password_resets_token_hash"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Listing(Base):
    __tablename__ = "listings"
    __table_args__ = (
        CheckConstraint("rent_kzt > 0", name="ck_listing_rent_positive"),
        CheckConstraint("utilities_kzt IS NULL OR utilities_kzt >= 0", name="ck_listing_util"),
        CheckConstraint("deposit_kzt >= 0", name="ck_listing_deposit"),
        CheckConstraint("commission_pct >= 0 AND commission_pct <= 100", name="ck_listing_comm"),
        CheckConstraint("rooms >= 0 AND rooms <= 20", name="ck_listing_rooms"),
        Index("ix_listings_search", "city", "status", "monthly_total_kzt"),
        Index("ix_listings_geo", "lat", "lng"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(140))
    description: Mapped[str] = mapped_column(String(4000), default="")
    city: Mapped[str] = mapped_column(String(60))
    district: Mapped[str] = mapped_column(String(80), default="")
    address: Mapped[str] = mapped_column(String(200))
    lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    lng: Mapped[float | None] = mapped_column(Float, nullable=True)
    rooms: Mapped[int] = mapped_column(Integer)
    area_m2: Mapped[float | None] = mapped_column(Float, nullable=True)
    rent_kzt: Mapped[int] = mapped_column(Integer)
    utilities_included: Mapped[bool] = mapped_column(Boolean, default=False)
    utilities_kzt: Mapped[int | None] = mapped_column(Integer, nullable=True)
    deposit_kzt: Mapped[int] = mapped_column(Integer, default=0)
    commission_pct: Mapped[float] = mapped_column(Numeric(5, 2), default=0)
    monthly_total_kzt: Mapped[int] = mapped_column(Integer)
    # Invented demonstration listing, marked so that it can be shown as such or hidden.
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    monthly_total_complete: Mapped[bool] = mapped_column(Boolean)
    available_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[ListingStatus] = mapped_column(
        Enum(ListingStatus, name="listing_status"), default=ListingStatus.active
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)
    owner: Mapped[User] = relationship()


class PriceChange(Base):
    __tablename__ = "price_changes"
    id: Mapped[int] = mapped_column(primary_key=True)
    listing_id: Mapped[int] = mapped_column(
        ForeignKey("listings.id", ondelete="CASCADE"), index=True
    )
    old_total_kzt: Mapped[int] = mapped_column(Integer)
    new_total_kzt: Mapped[int] = mapped_column(Integer)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class ViewingSlot(Base):
    __tablename__ = "viewing_slots"
    __table_args__ = (
        UniqueConstraint("listing_id", "starts_at", name="uq_slot_listing_start"),
        CheckConstraint("ends_at > starts_at", name="ck_slot_order"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    listing_id: Mapped[int] = mapped_column(
        ForeignKey("listings.id", ondelete="CASCADE"), index=True
    )
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Booking(Base):
    """One confirmed booking per slot, enforced by a partial unique index (no double booking)."""

    __tablename__ = "bookings"
    __table_args__ = (
        Index(
            "uq_booking_one_confirmed_per_slot",
            "slot_id",
            unique=True,
            postgresql_where=text("status = 'confirmed'"),
        ),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    slot_id: Mapped[int] = mapped_column(ForeignKey("viewing_slots.id", ondelete="CASCADE"))
    renter_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    status: Mapped[BookingStatus] = mapped_column(
        Enum(BookingStatus, name="booking_status"), default=BookingStatus.confirmed
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    slot: Mapped[ViewingSlot] = relationship()


class Review(Base):
    """One per side of a completed viewing. Visibility rules live in app/lifecycle.py."""

    __tablename__ = "reviews"
    __table_args__ = (
        UniqueConstraint("booking_id", "author_side", name="uq_review_booking_side"),
        CheckConstraint("rating >= 1 AND rating <= 5", name="ck_review_rating"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    booking_id: Mapped[int] = mapped_column(ForeignKey("bookings.id", ondelete="CASCADE"))
    author_side: Mapped[Side] = mapped_column(Enum(Side, name="booking_side"))
    rating: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Deposit(Base):
    """SANDBOX escrow of one completed viewing. No money moves (app/escrow.py)."""

    __tablename__ = "deposits"
    __table_args__ = (CheckConstraint("amount_kzt > 0", name="ck_deposit_amount"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    # No cascade: a booking with a deposit history cannot be deleted.
    booking_id: Mapped[int] = mapped_column(ForeignKey("bookings.id"), unique=True)
    amount_kzt: Mapped[int] = mapped_column(Integer)
    state: Mapped[DepositState] = mapped_column(Enum(DepositState, name="deposit_state"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class DepositEvent(Base):
    """Append-only: a database trigger refuses UPDATE and DELETE (migration 0005)."""

    __tablename__ = "deposit_events"
    __table_args__ = (
        UniqueConstraint("deposit_id", "idempotency_key", name="uq_deposit_event_key"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    deposit_id: Mapped[int] = mapped_column(ForeignKey("deposits.id"))
    idempotency_key: Mapped[str] = mapped_column(String(64))
    action: Mapped[str] = mapped_column(String(20))
    from_state: Mapped[str | None] = mapped_column(String(20), nullable=True)
    to_state: Mapped[str] = mapped_column(String(20))
    actor_side: Mapped[Side] = mapped_column(Enum(Side, name="booking_side"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class PriceAlert(Base):
    __tablename__ = "price_alerts"
    __table_args__ = (UniqueConstraint("user_id", "listing_id", name="uq_alert_user_listing"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    listing_id: Mapped[int] = mapped_column(
        ForeignKey("listings.id", ondelete="CASCADE"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Notification(Base):
    """Outbox row for each alert; delivery happens out of the request path."""

    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notifications_pending", "id", postgresql_where=text("sent_at IS NULL")),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(40))
    payload: Mapped[str] = mapped_column(String(2000))
    idempotency_key: Mapped[str] = mapped_column(String(80), unique=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    # Null means due now (or never again once attempts reached the limit).
    next_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class FunnelCount(Base):
    """Aggregate funnel counters. Deliberately no visitor, session, user or listing identifier."""

    __tablename__ = "funnel_counts"
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    event: Mapped[str] = mapped_column(String(20), primary_key=True)
    source: Mapped[str] = mapped_column(String(20), primary_key=True)
    medium: Mapped[str] = mapped_column(String(20), primary_key=True)
    campaign: Mapped[str] = mapped_column(String(30), primary_key=True)
    count: Mapped[int] = mapped_column(Integer, default=1)


class PilotMember(Base):
    """One manually confirmed external account. No links to anonymous events."""

    __tablename__ = "pilot_members"
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    verified_day: Mapped[date] = mapped_column(Date)
    returned: Mapped[bool] = mapped_column(Boolean, default=False)
