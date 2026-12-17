import re
from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)

from app.escrow import DepositAction
from app.lifecycle import BookingAction
from app.locations import AreaKind, area_key, find_city
from app.models import BookingStatus, DepositState, ListingStatus, Role, Side

KZT = Annotated[int, Field(ge=0, le=100_000_000, description="Amount in Kazakhstani tenge")]


class Problem(BaseModel):
    detail: str


class AreaOut(BaseModel):
    key: str
    ru: str
    kk: str


class CityOut(BaseModel):
    key: str = Field(description="Also the English name, and the value stored on listings")
    ru: str
    kk: str
    area_kind: AreaKind = Field(description="district: administrative; area: a local neighbourhood")
    areas: list[AreaOut]


class PasswordResetRequestIn(BaseModel):
    email: EmailStr
    lang: Literal["ru", "kk", "en"] = "ru"


class PasswordResetConfirmIn(BaseModel):
    token: str = Field(min_length=20, max_length=200)
    password: str = Field(min_length=10, max_length=128)


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
    display_name: str = Field(min_length=1, max_length=80)
    role: Role


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"  # noqa: S105  OAuth token type, not a secret
    expires_in: int


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    display_name: str
    role: Role
    telegram_linked: bool


class TelegramLinkOut(BaseModel):
    code: str
    instructions: str


class ListingIn(BaseModel):
    title: str = Field(min_length=3, max_length=140)
    description: str = Field(default="", max_length=4000)
    city: str = Field(min_length=2, max_length=60)
    district: str = Field(default="", max_length=80)
    address: str = Field(min_length=3, max_length=200)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    rooms: int = Field(ge=0, le=20)
    area_m2: float | None = Field(default=None, gt=0, le=2000)
    rent_kzt: KZT = Field(gt=0)
    utilities_included: bool = False
    utilities_kzt: KZT | None = None
    deposit_kzt: KZT = 0
    commission_pct: float = Field(default=0, ge=0, le=100)
    available_from: date | None = None

    @field_validator("city")
    @classmethod
    def known_city(cls, value: str) -> str:
        city = find_city(value)
        if city is None:
            raise ValueError("Turaq does not cover this city yet")
        return city.key

    @model_validator(mode="after")
    def known_district(self) -> "ListingIn":
        city = find_city(self.city)
        if city and self.district:
            self.district = area_key(city, self.district)
        return self


class ListingPatch(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=140)
    description: str | None = Field(default=None, max_length=4000)
    rent_kzt: KZT | None = Field(default=None, gt=0)
    utilities_included: bool | None = None
    utilities_kzt: KZT | None = None
    deposit_kzt: KZT | None = None
    commission_pct: float | None = Field(default=None, ge=0, le=100)
    status: ListingStatus | None = None

    @field_validator(
        "title",
        "description",
        "rent_kzt",
        "utilities_included",
        "deposit_kzt",
        "commission_pct",
        "status",
        mode="before",
    )
    @classmethod
    def _not_null(cls, value: object) -> object:
        """Omit a field to keep it; only utilities_kzt may be set to null (unknown)."""
        if value is None:
            raise ValueError("cannot be null")
        return value


class ContactIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    phone: str = Field(max_length=32, description="International format, e.g. +7 701 ...")
    consent: Literal[True] = Field(
        description="The lister confirms they are allowed to publish this name and number"
    )

    @field_validator("name")
    @classmethod
    def _trimmed(cls, value: str) -> str:
        value = " ".join(value.split())
        if len(value) < 2:
            raise ValueError("enter a name")
        return value

    @field_validator("phone")
    @classmethod
    def _international(cls, value: str) -> str:
        digits = re.sub(r"[\s().-]", "", value)
        if re.fullmatch(r"\+[1-9][0-9]{9,14}", digits) is None:
            raise ValueError("enter the number with + and the country code")
        return digits


class ContactOut(BaseModel):
    available: bool = Field(description="False when the lister has published no contact")
    demo: bool = Field(description="True for a placeholder that cannot be called")
    name: str | None = None
    phone: str | None = None


class CostBreakdown(BaseModel):
    rent_kzt: int
    utilities_included: bool
    utilities_kzt: int | None
    monthly_total_kzt: int
    monthly_total_complete: bool = Field(
        description="False when utilities are excluded and their amount is unknown"
    )
    deposit_kzt: int
    commission_pct: float
    move_in_kzt: int


class ListingOut(BaseModel):
    id: int
    owner_id: int
    title: str
    description: str
    city: str
    district: str
    address: str
    lat: float | None
    lng: float | None
    rooms: int
    area_m2: float | None
    available_from: date | None
    status: ListingStatus
    cost: CostBreakdown
    distance_km: float | None = None
    demo: bool = Field(default=False, description="An invented demonstration listing")
    created_at: datetime
    updated_at: datetime


class ListingPage(BaseModel):
    items: list[ListingOut]
    total: int
    page: int
    page_size: int


class AdjustmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    factor: Literal["high_demand", "no_demand", "on_market_30_days", "on_market_60_days"]
    percent: int


class DynamicRentOut(BaseModel):
    """Demand-based advice. It never changes the listing price."""

    model_config = ConfigDict(from_attributes=True)
    base_rent_kzt: int
    suggested_rent_kzt: int
    total_percent: int
    requests: int = Field(description="Viewing requests for this listing in the last 14 days")
    comparable_average_requests: float
    days_on_market: int
    adjustments: list[AdjustmentOut]


class AuthProvidersOut(BaseModel):
    google: bool


class PriceChangeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    old_total_kzt: int
    new_total_kzt: int
    changed_at: datetime


class PriceInsightOut(BaseModel):
    """Computed from other active listings; not a valuation and not a model."""

    model_config = ConfigDict(from_attributes=True)
    status: Literal["ok", "not_enough_data"]
    scope: Literal["district", "city"] | None
    sample_size: int
    min_sample: int
    median_total_kzt: int | None
    percentile: int | None = Field(
        description="Share of comparables that are cheaper; null when utilities are unknown"
    )
    suggested_rent_min_kzt: int | None
    suggested_rent_max_kzt: int | None
    dynamic: DynamicRentOut | None = Field(
        default=None, description="Null without enough comparables or a known utilities amount"
    )


class SlotIn(BaseModel):
    starts_at: AwareDatetime
    ends_at: AwareDatetime


class SlotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    listing_id: int
    starts_at: datetime
    ends_at: datetime
    booked: bool = False


class BookingOut(BaseModel):
    id: int
    slot_id: int
    listing_id: int
    starts_at: datetime
    status: BookingStatus
    created_at: datetime
    completed_at: datetime | None
    side: Side = Field(description="The caller's side of this booking")
    allowed_actions: list[BookingAction] = Field(
        description="Transitions the caller may make now, from the server's transition table"
    )


class ReviewIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    rating: int = Field(ge=1, le=5)
    text: str = Field(min_length=1, max_length=500)


class ReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    author_side: Side
    rating: int
    text: str
    created_at: datetime


class ReviewsOut(BaseModel):
    """What the caller may see of the two reviews of one viewing."""

    booking_id: int
    mine: ReviewOut | None
    theirs: ReviewOut | None = Field(
        description="Null until both sides have reviewed or the review window has passed"
    )
    can_review: bool
    window_ends_at: datetime | None


class DepositActionIn(BaseModel):
    action: DepositAction


class DepositEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    action: str
    from_state: DepositState | None
    to_state: DepositState
    actor_side: Side
    created_at: datetime


class DepositOut(BaseModel):
    """A SANDBOX record. No money moves and no payment provider is connected."""

    sandbox: Literal[True]
    notice: str
    booking_id: int
    amount_kzt: int = Field(description="The listing's deposit when the record was created")
    state: DepositState
    resolution: DepositState | None = Field(description="How a resolved dispute ended")
    allowed_actions: list[DepositAction]
    events: list[DepositEventOut]


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    listing_id: int
    created_at: datetime


class PlaceNearby(BaseModel):
    name: str
    kind: str
    distance_m: int


class NearbyOut(BaseModel):
    listing_id: int
    available: bool = Field(description="False when the places provider is unavailable")
    places: list[PlaceNearby]


class FunnelEventIn(BaseModel):
    """Closed lists only, so free text (and with it personal data) cannot be stored."""

    model_config = ConfigDict(extra="forbid")
    event: Literal[
        "first_visit",
        "visit",
        "search",
        "detail",
        "share",
        "signup",
        "booking",
        "alert",
        "return_d7",
    ]
    utm_source: Literal["direct", "share", "telegram", "other"] = "direct"
    utm_medium: Literal["none", "copy", "native", "telegram", "other"] = "none"
    utm_campaign: Literal["none", "listing_cost", "other"] = "none"
    cohort: date | None = Field(default=None, description="First-visit day, only for return_d7")

    @model_validator(mode="after")
    def _cohort_only_for_return(self) -> "FunnelEventIn":
        if (self.event == "return_d7") != (self.cohort is not None):
            raise ValueError("cohort is required for return_d7 and not allowed otherwise")
        return self


class Health(BaseModel):
    status: str


class AdvisorStatus(BaseModel):
    enabled: bool


class AdvisorQuestion(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    language: Literal["en", "ru", "kk"] = "en"


class AdvisorAnswer(BaseModel):
    answer: str
    model: str
    ai_generated: Literal[True] = True


class AdvisorSearchQuestion(AdvisorQuestion):
    """A question about the catalogue, with the search filters it is asked under."""

    city: str | None = Field(default=None, max_length=80)
    district: str | None = Field(default=None, max_length=80)
    rooms: int | None = Field(default=None, ge=0, le=20)
    max_total: int | None = Field(default=None, ge=0)
    complete_only: bool = False


class AdvisorSearchAnswer(BaseModel):
    answer: str | None = Field(description="Null when nothing matches: the model is not asked")
    model: str | None
    ai_generated: bool
    total: int = Field(description="Listings matching the filters")
    listings: list["ListingOut"] = Field(description="The ones the answer is based on")
    demo: bool = Field(description="Whether any of them is a made-up demonstration listing")
