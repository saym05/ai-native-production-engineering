import logging
import math
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated, Any, Literal

from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import ColumnElement, Float, Select, cast, func, null, select, type_coerce
from sqlalchemy.exc import IntegrityError

from app import notifications
from app.config import get_settings
from app.costs import monthly_cost
from app.insight import MIN_SAMPLE, price_insight
from app.integrations import geo
from app.integrations.resilience import ExternalUnavailable
from app.locations import area_key, find_city
from app.models import (
    Booking,
    BookingStatus,
    Listing,
    ListingStatus,
    PriceAlert,
    PriceChange,
    User,
    ViewingSlot,
)
from app.pricing import DEMAND_WINDOW, dynamic_rent
from app.schemas import (
    AlertOut,
    ContactIn,
    ContactOut,
    CostBreakdown,
    DynamicRentOut,
    ListingIn,
    ListingOut,
    ListingPage,
    ListingPatch,
    NearbyOut,
    PlaceNearby,
    PriceChangeOut,
    PriceInsightOut,
    Problem,
    SlotIn,
    SlotOut,
)
from app.security import DB, CurrentUser, Lister

router = APIRouter(prefix="/api/v1", tags=["listings"])
log = logging.getLogger("turaq.listings")
NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"model": Problem}}


def apply_cost(listing: Listing) -> None:
    c = monthly_cost(
        listing.rent_kzt,
        listing.utilities_included,
        listing.utilities_kzt,
        listing.deposit_kzt,
        listing.commission_pct,
    )
    listing.monthly_total_kzt, listing.monthly_total_complete = c.total_kzt, c.complete


def distance_km_to(lat: float, lng: float) -> ColumnElement[float]:
    """Great-circle distance in km from (lat, lng) to each listing, as a SQL expression."""
    half_dlat = func.radians(Listing.lat - lat) / 2
    half_dlng = func.radians(Listing.lng - lng) / 2
    a = func.power(func.sin(half_dlat), 2) + math.cos(math.radians(lat)) * func.cos(
        func.radians(Listing.lat)
    ) * func.power(func.sin(half_dlng), 2)
    return type_coerce(2 * 6371.0 * func.asin(func.sqrt(func.least(1.0, a))), Float)


def to_out(item: Listing, distance_km: float | None = None) -> ListingOut:
    c = monthly_cost(
        item.rent_kzt,
        item.utilities_included,
        item.utilities_kzt,
        item.deposit_kzt,
        item.commission_pct,
    )
    return ListingOut(
        id=item.id,
        owner_id=item.owner_id,
        title=item.title,
        description=item.description,
        city=item.city,
        district=item.district,
        address=item.address,
        lat=item.lat,
        lng=item.lng,
        rooms=item.rooms,
        area_m2=item.area_m2,
        available_from=item.available_from,
        status=item.status,
        created_at=item.created_at,
        updated_at=item.updated_at,
        distance_km=distance_km,
        demo=item.is_demo,
        cost=CostBreakdown(
            rent_kzt=item.rent_kzt,
            utilities_included=item.utilities_included,
            utilities_kzt=item.utilities_kzt,
            monthly_total_kzt=c.total_kzt,
            monthly_total_complete=c.complete,
            deposit_kzt=item.deposit_kzt,
            commission_pct=float(item.commission_pct),
            move_in_kzt=c.move_in_kzt,
        ),
    )


def percent(value: float) -> Decimal:
    """Rounded as the column stores it, so create and read return the same move-in total."""
    return Decimal(str(value)).quantize(Decimal("0.01"), ROUND_HALF_UP)


def get_owned(db: DB, listing_id: int, user: User) -> Listing:
    item = db.get(Listing, listing_id)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Listing not found")
    if item.owner_id != user.id:  # object-level authorization (IDOR guard)
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not your listing")
    return item


def hidden(item: Listing) -> bool:
    """A demonstration listing while the demonstration catalogue is switched off."""
    return item.is_demo and not get_settings().demo_visible


def matching(
    city: str | None = None,
    district: str | None = None,
    min_total: int | None = None,
    max_total: int | None = None,
    rooms: int | None = None,
    complete_only: bool = False,
) -> Select[tuple[Listing]]:
    """Active listings that pass the search filters; the advisor searches with the same ones."""
    q: Select[tuple[Listing]] = select(Listing).where(Listing.status == ListingStatus.active)
    if not get_settings().demo_visible:
        q = q.where(Listing.is_demo.is_(False))
    known = find_city(city) if city else None
    if city:
        q = q.where(func.lower(Listing.city) == (known.key if known else city).lower())
    if district:
        wanted = area_key(known, district) if known else district
        q = q.where(func.lower(Listing.district) == wanted.lower())
    if min_total is not None:
        q = q.where(Listing.monthly_total_kzt >= min_total)
    if max_total is not None:
        q = q.where(Listing.monthly_total_kzt <= max_total)
    if rooms is not None:
        q = q.where(Listing.rooms == rooms)
    if complete_only:
        q = q.where(Listing.monthly_total_complete.is_(True))
    return q


@router.get(
    "/listings",
    response_model=ListingPage,
    operation_id="searchListings",
    responses={
        422: {
            "description": "Invalid query parameters or min_total greater than max_total",
            "content": {
                "application/json": {
                    "schema": {
                        "oneOf": [
                            {"$ref": "#/components/schemas/Problem"},
                            {"$ref": "#/components/schemas/HTTPValidationError"},
                        ]
                    }
                }
            },
        }
    },
)
def search(
    db: DB,
    city: str | None = None,
    district: str | None = None,
    min_total: Annotated[int | None, Query(ge=0)] = None,
    max_total: Annotated[int | None, Query(ge=0)] = None,
    rooms: Annotated[int | None, Query(ge=0, le=20)] = None,
    complete_only: bool = False,
    near_lat: Annotated[float | None, Query(ge=-90, le=90)] = None,
    near_lng: Annotated[float | None, Query(ge=-180, le=180)] = None,
    radius_km: Annotated[float, Query(gt=0, le=50)] = 3.0,
    sort: Literal["total_asc", "total_desc", "newest", "distance"] = "total_asc",
    page: Annotated[int, Query(ge=1, le=1000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 20,
) -> ListingPage:
    if min_total is not None and max_total is not None and min_total > max_total:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "min_total must not exceed max_total"
        )
    q = matching(city, district, min_total, max_total, rooms, complete_only)
    geo_mode = near_lat is not None and near_lng is not None
    if geo_mode:
        assert near_lat is not None and near_lng is not None
        dlat = radius_km / 111.0  # bounding box prefilter on the (lat, lng) index
        dlng = radius_km / (111.0 * max(0.1, abs(math.cos(math.radians(near_lat)))))
        q = q.where(
            Listing.lat.between(near_lat - dlat, near_lat + dlat),
            Listing.lng.between(near_lng - dlng, near_lng + dlng),
        )
    order: dict[str, Any] = {
        "total_asc": Listing.monthly_total_kzt.asc(),
        "total_desc": Listing.monthly_total_kzt.desc(),
        "newest": Listing.created_at.desc(),
    }
    distance: ColumnElement[float] = cast(null(), Float)
    if geo_mode:
        assert near_lat is not None and near_lng is not None
        # Haversine in SQL so filtering, ordering and pagination happen in the database;
        # loading every match into the API process got the pods OOMKilled under load.
        distance = distance_km_to(near_lat, near_lng)
        q = q.where(distance <= radius_km)
        order["distance"] = distance.asc()
    total = db.scalar(select(func.count()).select_from(q.subquery())) or 0
    rows = db.execute(
        q.add_columns(distance)
        .order_by(order.get(sort, order["total_asc"]), Listing.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    items = [to_out(r, None if d is None else round(d, 2)) for r, d in rows]
    return ListingPage(items=items, total=total, page=page, page_size=page_size)


@router.post(
    "/listings",
    status_code=201,
    response_model=ListingOut,
    responses={403: {"model": Problem}},
    operation_id="createListing",
)
def create(body: ListingIn, user: Lister, db: DB) -> ListingOut:
    data = body.model_dump()
    data["commission_pct"] = percent(body.commission_pct)
    item = Listing(owner_id=user.id, **data)
    if item.lat is None or item.lng is None:
        db.commit()  # do not hold a connection during an external call
        try:
            point = geo.geocode(body.address, body.city)
            if point:
                item.lat, item.lng = point
        except ExternalUnavailable as exc:  # graceful degradation: save without coordinates
            log.warning("geocoding skipped: %s", exc)
    apply_cost(item)
    db.add(item)
    db.commit()
    return to_out(item)


@router.get(
    "/listings/{listing_id}",
    response_model=ListingOut,
    responses=NOT_FOUND,
    operation_id="getListing",
)
def get_one(listing_id: int, db: DB) -> ListingOut:
    item = db.get(Listing, listing_id)
    if item is None or hidden(item):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Listing not found")
    return to_out(item)


# No assigned +7 area code is 000, so this cannot reach anybody.
DEMO_PHONE = "+7 000 000 00 00"


@router.get(
    "/listings/{listing_id}/contact",
    response_model=ContactOut,
    responses={**NOT_FOUND, 401: {"model": Problem}},
    operation_id="getListingContact",
)
def get_contact(listing_id: int, user: CurrentUser, response: Response, db: DB) -> ContactOut:
    """Kept out of search and listing responses; fetched when a signed-in user asks for it."""
    item = db.get(Listing, listing_id)
    if (
        item is None
        or hidden(item)
        or (item.status != ListingStatus.active and item.owner_id != user.id)
    ):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Listing not found")
    response.headers["Cache-Control"] = "no-store"
    if item.is_demo:  # whatever is stored, an invented listing never shows a real number
        return ContactOut(available=True, demo=True, phone=DEMO_PHONE)
    if item.contact_phone is None:
        return ContactOut(available=False, demo=False)
    return ContactOut(available=True, demo=False, name=item.contact_name, phone=item.contact_phone)


@router.put(
    "/listings/{listing_id}/contact",
    response_model=ContactOut,
    responses={**NOT_FOUND, 403: {"model": Problem}, 409: {"model": Problem}},
    operation_id="setListingContact",
)
def set_contact(listing_id: int, body: ContactIn, user: Lister, db: DB) -> ContactOut:
    item = get_owned(db, listing_id, user)
    if item.is_demo:
        raise HTTPException(status.HTTP_409_CONFLICT, "Demonstration listings have no contact")
    item.contact_name, item.contact_phone = body.name, body.phone
    db.commit()
    return ContactOut(available=True, demo=False, name=body.name, phone=body.phone)


@router.delete(
    "/listings/{listing_id}/contact",
    status_code=204,
    responses={**NOT_FOUND, 403: {"model": Problem}},
    operation_id="deleteListingContact",
)
def delete_contact(listing_id: int, user: Lister, db: DB) -> None:
    item = get_owned(db, listing_id, user)
    item.contact_name = item.contact_phone = None
    db.commit()


@router.get(
    "/listings/{listing_id}/price-history",
    response_model=list[PriceChangeOut],
    responses=NOT_FOUND,
    operation_id="getPriceHistory",
)
def get_price_history(listing_id: int, db: DB) -> list[PriceChangeOut]:
    """Return recorded monthly total changes, oldest first."""
    item = db.get(Listing, listing_id)
    if item is None or hidden(item):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Listing not found")
    rows = db.scalars(
        select(PriceChange)
        .where(PriceChange.listing_id == listing_id)
        .order_by(PriceChange.changed_at.asc(), PriceChange.id.asc())
    )
    return [PriceChangeOut.model_validate(row) for row in rows]


@router.get(
    "/listings/{listing_id}/price-insight",
    response_model=PriceInsightOut,
    responses=NOT_FOUND,
    operation_id="getPriceInsight",
)
def get_price_insight(listing_id: int, db: DB) -> PriceInsightOut:
    item = db.get(Listing, listing_id)
    if item is None or hidden(item):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Listing not found")
    rows = db.execute(
        select(Listing.id, Listing.monthly_total_kzt, func.lower(Listing.district)).where(
            Listing.id != item.id,
            Listing.status == ListingStatus.active,
            func.lower(Listing.city) == func.lower(item.city),
            Listing.rooms == item.rooms,
            Listing.monthly_total_complete.is_(True),
            Listing.is_demo.is_(item.is_demo),  # invented flats never set the price of real ones
        )
    ).all()
    district = item.district.lower()
    utilities = 0 if item.utilities_included else item.utilities_kzt
    found = price_insight(
        item.monthly_total_kzt,
        item.monthly_total_complete,
        utilities,
        [total for _, total, d in rows if district and d == district],
        [total for _, total, _ in rows],
    )
    out = PriceInsightOut(min_sample=MIN_SAMPLE, **asdict(found))
    if found.median_total_kzt is not None and utilities is not None:
        base = found.median_total_kzt - utilities
        if base > 0:
            ids = [i for i, _, d in rows if found.scope == "city" or d == district]
            counts = viewing_requests(db, [item.id, *ids])
            out.dynamic = DynamicRentOut.model_validate(
                dynamic_rent(
                    base,
                    counts.get(item.id, 0),
                    [counts.get(i, 0) for i in ids],
                    (datetime.now(UTC) - item.created_at).days,
                )
            )
    return out


def viewing_requests(db: DB, listing_ids: list[int]) -> dict[int, int]:
    """Viewing requests per listing within the demand window, cancelled ones excluded."""
    q = (
        select(ViewingSlot.listing_id, func.count())
        .join(Booking, Booking.slot_id == ViewingSlot.id)
        .where(
            ViewingSlot.listing_id.in_(listing_ids),
            Booking.status != BookingStatus.cancelled,
            Booking.created_at > datetime.now(UTC) - DEMAND_WINDOW,
        )
        .group_by(ViewingSlot.listing_id)
    )
    return {listing: count for listing, count in db.execute(q)}


@router.patch(
    "/listings/{listing_id}",
    response_model=ListingOut,
    responses={**NOT_FOUND, 403: {"model": Problem}},
    operation_id="updateListing",
)
def update(listing_id: int, body: ListingPatch, user: Lister, db: DB) -> ListingOut:
    item = get_owned(db, listing_id, user)
    old_total, old_complete = item.monthly_total_kzt, item.monthly_total_complete
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(item, k, percent(v) if k == "commission_pct" else v)
    apply_cost(item)
    # A total that shrinks only because the utilities amount was removed is not a price drop.
    lost_utilities = old_complete and not item.monthly_total_complete
    if item.monthly_total_kzt < old_total and not lost_utilities:
        # Alert only on a new low for the day, so moving the price up and down is silent.
        lowest_today = db.scalar(
            select(func.min(PriceChange.new_total_kzt)).where(
                PriceChange.listing_id == item.id,
                PriceChange.changed_at > datetime.now(UTC) - timedelta(days=1),
            )
        )
        change = PriceChange(
            listing_id=item.id, old_total_kzt=old_total, new_total_kzt=item.monthly_total_kzt
        )
        db.add(change)
        db.flush()
        new_low = lowest_today is None or item.monthly_total_kzt < lowest_today
        if new_low:  # written in this transaction; the worker process sends it
            notifications.enqueue_price_drop(db, item, old_total, change.id)
    db.commit()
    return to_out(item)


@router.get(
    "/listings/{listing_id}/nearby",
    response_model=NearbyOut,
    responses=NOT_FOUND,
    operation_id="getNearby",
)
def nearby(listing_id: int, db: DB) -> NearbyOut:
    item = db.get(Listing, listing_id)
    if item is None or hidden(item):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Listing not found")
    if item.lat is None or item.lng is None:
        return NearbyOut(listing_id=item.id, available=False, places=[])
    db.commit()  # do not hold a connection during an external call
    try:
        places = geo.nearby(round(item.lat, 4), round(item.lng, 4))
    except ExternalUnavailable as exc:
        log.warning("nearby degraded: %s", exc)
        return NearbyOut(listing_id=item.id, available=False, places=[])
    return NearbyOut(
        listing_id=item.id,
        available=True,
        places=[PlaceNearby(name=p.name, kind=p.kind, distance_m=p.distance_m) for p in places],
    )


@router.get(
    "/listings/{listing_id}/slots",
    response_model=list[SlotOut],
    responses=NOT_FOUND,
    operation_id="listSlots",
)
def list_slots(listing_id: int, db: DB) -> list[SlotOut]:
    item = db.get(Listing, listing_id)
    if item is None or hidden(item):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Listing not found")
    booked = set(
        db.scalars(
            select(Booking.slot_id)
            .join(ViewingSlot)
            .where(ViewingSlot.listing_id == listing_id, Booking.status == BookingStatus.confirmed)
        )
    )
    slots = db.scalars(
        select(ViewingSlot)
        .where(ViewingSlot.listing_id == listing_id, ViewingSlot.starts_at >= datetime.now(UTC))
        .order_by(ViewingSlot.starts_at)
    ).all()
    return [
        SlotOut(
            id=s.id,
            listing_id=s.listing_id,
            starts_at=s.starts_at,
            ends_at=s.ends_at,
            booked=s.id in booked,
        )
        for s in slots
    ]


@router.post(
    "/listings/{listing_id}/slots",
    status_code=201,
    response_model=SlotOut,
    responses={
        **NOT_FOUND,
        403: {"model": Problem},
        409: {"model": Problem},
        422: {"model": Problem},
    },
    operation_id="createSlot",
)
def create_slot(listing_id: int, body: SlotIn, user: Lister, db: DB) -> SlotOut:
    item = get_owned(db, listing_id, user)
    if body.ends_at <= body.starts_at or body.starts_at <= datetime.now(UTC):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Slot must be in the future and end after it starts",
        )
    # Lock the listing so two parallel requests cannot create overlapping slots.
    db.execute(select(Listing.id).where(Listing.id == item.id).with_for_update())
    overlap = db.scalar(
        select(ViewingSlot.id)
        .where(
            ViewingSlot.listing_id == item.id,
            ViewingSlot.starts_at < body.ends_at,
            ViewingSlot.ends_at > body.starts_at,
        )
        .limit(1)
    )
    if overlap is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Slot overlaps an existing one")
    slot = ViewingSlot(listing_id=item.id, starts_at=body.starts_at, ends_at=body.ends_at)
    db.add(slot)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Slot already exists") from None
    return SlotOut.model_validate(slot)


@router.post(
    "/listings/{listing_id}/alerts",
    status_code=201,
    response_model=AlertOut,
    responses={**NOT_FOUND, 409: {"model": Problem}},
    operation_id="createPriceAlert",
)
def create_alert(listing_id: int, user: CurrentUser, db: DB) -> AlertOut:
    item = db.get(Listing, listing_id)
    if item is None or hidden(item):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Listing not found")
    alert = PriceAlert(user_id=user.id, listing_id=listing_id)
    db.add(alert)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Alert already exists") from None
    return AlertOut.model_validate(alert)


@router.get("/me/alerts", response_model=list[AlertOut], operation_id="listMyAlerts")
def my_alerts(user: CurrentUser, db: DB) -> list[AlertOut]:
    rows = db.scalars(select(PriceAlert).where(PriceAlert.user_id == user.id)).all()
    return [AlertOut.model_validate(a) for a in rows]
