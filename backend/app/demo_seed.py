"""The demonstration catalogue: 70 invented listings in the seven covered cities.

`python -m app.demo_seed` adds whatever is missing and leaves everything else alone, so it is safe
to run on every start. The flats, prices and addresses are made up and each description says so.
Pins are approximate: district positions from OpenStreetMap (Nominatim, 2026-12-15, ODbL), pulled
toward the city centre, or a point near the centre where OpenStreetMap had no match.
"""

import random
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_engine
from app.locations import CITIES, City
from app.models import Listing, Role, User, ViewingSlot, now
from app.routers.listings import apply_cost
from app.security import hash_password

# The .invalid domain is refused at registration and sign-in, so this account cannot be taken.
OWNER_EMAIL = "demo-catalogue@turaq.invalid"
DISCLOSURE = "Демонстрационное объявление: квартира, цены и адрес вымышлены."

COUNTS = {
    "Almaty": 16,
    "Astana": 14,
    "Shymkent": 10,
    "Karaganda": 9,
    "Aktobe": 8,
    "Pavlodar": 7,
    "Kaskelen": 6,
}
# Rooms in the order listings are made; 0 is a studio.
ROOMS = (1, 2, 1, 0, 2, 3, 1, 2, 4, 1, 3, 0, 2, 1, 3, 2)
# Monthly rent range in KZT for 0, 1, 2, 3 and 4 rooms.
RENT = {
    "Almaty": ((230, 260), (250, 320), (330, 450), (450, 600), (620, 750)),
    "Astana": ((225, 250), (240, 300), (310, 420), (420, 560), (580, 700)),
    "Shymkent": ((100, 120), (140, 180), (190, 240), (250, 320), (340, 380)),
    "Karaganda": ((90, 110), (120, 160), (160, 220), (230, 280), (300, 340)),
    "Aktobe": ((95, 110), (130, 170), (180, 230), (240, 290), (310, 350)),
    "Pavlodar": ((80, 95), (110, 140), (150, 200), (210, 260), (270, 300)),
    "Kaskelen": ((85, 100), (130, 160), (170, 220), (240, 280), (290, 320)),
}
AREA_M2 = ((22, 32), (34, 45), (50, 68), (72, 95), (100, 125))
UTILITIES = ((15, 20), (18, 30), (22, 38), (30, 45), (38, 55))

PINS: dict[tuple[str, str], tuple[float, float]] = {
    ("Almaty", "Alatau"): (43.266, 76.859),
    ("Almaty", "Almaly"): (43.251, 76.906),
    ("Almaty", "Auezov"): (43.231, 76.870),
    ("Almaty", "Bostandyk"): (43.208, 76.908),
    ("Almaty", "Medeu"): (43.232, 76.950),
    ("Almaty", "Nauryzbay"): (43.215, 76.842),
    ("Almaty", "Turksib"): (43.283, 76.927),
    ("Almaty", "Zhetysu"): (43.279, 76.904),
    ("Astana", "Almaty"): (51.155, 71.470),
    ("Astana", "Baikonur"): (51.153, 71.435),
    ("Astana", "Nura"): (51.108, 71.403),
    ("Astana", "Saraishyk"): (51.112, 71.495),
    ("Astana", "Saryarka"): (51.175, 71.409),
    ("Astana", "Yesil"): (51.115, 71.415),
    ("Shymkent", "Abai"): (42.350, 69.555),
    ("Shymkent", "Al-Farabi"): (42.290, 69.587),
    ("Shymkent", "Enbekshi"): (42.300, 69.640),
    ("Shymkent", "Karatau"): (42.338, 69.645),
    ("Shymkent", "Turan"): (42.330, 69.550),
    ("Karaganda", "Alikhan Bokeikhan"): (49.780, 73.130),
    ("Karaganda", "Kazybek Bi"): (49.815, 73.100),
    ("Aktobe", "Almaty"): (50.284, 57.200),
    ("Aktobe", "Astana"): (50.295, 57.150),
    ("Pavlodar", "Dachny"): (52.270, 76.975),
    ("Pavlodar", "Dostyk"): (52.265, 76.990),
    ("Pavlodar", "Usolsky"): (52.250, 76.955),
    ("Kaskelen", "Altyn Auyl"): (43.202, 76.661),
    ("Kaskelen", "Yuzhny"): (43.188, 76.625),
}

_ADJECTIVES = (
    "Светлая",
    "Уютная",
    "Тихая",
    "Просторная",
    "Обновлённая",
    "Тёплая",
    "Аккуратная",
    "Современная",
)
_COMFORTS = (
    "Есть стиральная машина.",
    "Кухонный гарнитур и холодильник остаются.",
    "Балкон застеклён.",
    "Окна выходят во двор.",
    "Рядом остановка общественного транспорта.",
    "Подключён интернет.",
    "Спальное место и шкаф уже есть.",
)


@dataclass(frozen=True)
class DemoListing:
    title: str
    description: str
    city: str
    district: str
    address: str
    lat: float
    lng: float
    rooms: int
    area_m2: float
    rent_kzt: int
    utilities_included: bool
    utilities_kzt: int | None
    deposit_kzt: int
    commission_pct: int
    available_in_days: int
    age_hours: int


def _place(city: City, area_ru: str) -> str:
    if city.area_kind == "area":
        return f"мкр {area_ru}"
    # "Медеуский район", but "район Астана" and "район имени Казыбек би".
    return f"{area_ru} район" if area_ru.endswith("ский") else f"район {area_ru}"


def catalogue() -> list[DemoListing]:
    """The same 70 listings on every run."""
    rng = random.Random(2026)  # noqa: S311  (repeatable demo data, not a secret)
    listings: list[DemoListing] = []
    titles: set[str] = set()
    for city in CITIES:
        for i in range(COUNTS[city.key]):
            n = len(listings)
            area = city.areas[i % len(city.areas)]
            rooms = ROOMS[i % len(ROOMS)]
            place = _place(city, area.ru)
            kind = "студия" if rooms == 0 else f"{rooms}-комнатная квартира"
            low, high = RENT[city.key][rooms]
            rent = rng.randrange(low, high + 1, 5) * 1000
            unknown = n % 7 in (2, 5)  # 20 of 70
            included = not unknown and n % 9 == 0
            utilities = None if unknown or included else rng.randint(*UTILITIES[rooms]) * 1000
            floors = rng.choice((5, 9, 12, 16))
            terms = (
                "Коммунальные услуги включены в аренду."
                if included
                else "Сумму коммунальных услуг владелец пока не указал."
                if unknown
                else "Коммунальные услуги оплачиваются отдельно, сумма указана в объявлении."
            )
            comforts = " ".join(rng.sample(_COMFORTS, 2))
            lat, lng = PINS[(city.key, area.key)]
            # The first adjective, from a rotating start, that makes a title nobody has yet.
            title = next(
                t
                for k in range(len(_ADJECTIVES))
                if (t := f"{_ADJECTIVES[(i + k) % len(_ADJECTIVES)]} {kind}, {place}") not in titles
            )
            titles.add(title)
            listings.append(
                DemoListing(
                    title=title,
                    description=(
                        f"Этаж {rng.randint(2, floors)} из {floors}. {comforts} {terms} "
                        f"{DISCLOSURE}"
                    ),
                    city=city.key,
                    district=area.key,
                    address=f"Демо-адрес {i + 1}, дом не указан",
                    lat=round(lat + rng.uniform(-0.006, 0.006), 5),
                    lng=round(lng + rng.uniform(-0.008, 0.008), 5),
                    rooms=rooms,
                    area_m2=float(rng.randint(*AREA_M2[rooms])),
                    rent_kzt=rent,
                    utilities_included=included,
                    utilities_kzt=utilities,
                    deposit_kzt=rng.choice((0, rent // 2, rent, rent)),
                    commission_pct=rng.choice((0, 0, 50, 100)),
                    available_in_days=rng.randint(0, 45),
                    age_hours=rng.randint(2, 24 * 60),
                )
            )
    return listings


def _owner(db: Session) -> User:
    owner = db.scalar(select(User).where(User.email == OWNER_EMAIL))
    if owner is None:
        # A random password that is thrown away: nobody signs in as the demo catalogue.
        owner = User(
            email=OWNER_EMAIL,
            password_hash=hash_password(secrets.token_urlsafe(32)),
            display_name="Демо-каталог",
            role=Role.lister,
        )
        db.add(owner)
        db.flush()
    return owner


def _add_slots(db: Session, listing: Listing, moment: datetime) -> int:
    """Two viewing times for a listing that has none ahead of it."""
    ahead = db.scalar(
        select(func.count())
        .select_from(ViewingSlot)
        .where(ViewingSlot.listing_id == listing.id, ViewingSlot.starts_at > moment)
    )
    if ahead:
        return 0
    almaty = moment.astimezone(timezone(timedelta(hours=5)))
    day = almaty.replace(minute=0, second=0, microsecond=0)
    offset = 2 + listing.id % 7
    for days, hour in ((offset, 11), (offset + 2, 18)):
        start = day.replace(hour=hour) + timedelta(days=days)
        db.add(
            ViewingSlot(
                listing_id=listing.id, starts_at=start, ends_at=start + timedelta(minutes=30)
            )
        )
    return 2


def seed(db: Session, moment: datetime | None = None) -> tuple[int, int]:
    """Add missing demo listings and viewing times. Returns how many of each were added."""
    moment = moment or now()
    # One seeder at a time: two containers starting together must not both insert.
    db.execute(select(func.pg_advisory_xact_lock(1_413_829_169)))
    owner = _owner(db)
    # City and demo address identify a demo flat; its title may be reworded later.
    mine = db.scalars(select(Listing).where(Listing.owner_id == owner.id))
    have = {(row.city, row.address): row for row in mine}
    added = slots = 0
    for demo in catalogue():
        listing = have.get((demo.city, demo.address))
        if listing is None:
            created = moment - timedelta(hours=demo.age_hours)
            listing = Listing(
                owner_id=owner.id,
                title=demo.title,
                description=demo.description,
                city=demo.city,
                district=demo.district,
                address=demo.address,
                lat=demo.lat,
                lng=demo.lng,
                rooms=demo.rooms,
                area_m2=demo.area_m2,
                rent_kzt=demo.rent_kzt,
                utilities_included=demo.utilities_included,
                utilities_kzt=demo.utilities_kzt,
                deposit_kzt=demo.deposit_kzt,
                commission_pct=demo.commission_pct,
                available_from=(moment + timedelta(days=demo.available_in_days)).date(),
                created_at=created,
                updated_at=created,
            )
            apply_cost(listing)
            db.add(listing)
            db.flush()
            added += 1
        slots += _add_slots(db, listing, moment)
    db.commit()
    return added, slots


def main() -> None:
    with Session(get_engine(), expire_on_commit=False) as db:
        added, slots = seed(db)
    print(f"demo catalogue: {added} listings and {slots} viewing times added (made-up data)")


if __name__ == "__main__":
    main()
