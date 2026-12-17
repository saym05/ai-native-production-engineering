"""The demonstration catalogue: 70 invented listings in the seven covered cities.

`python -m app.demo_seed` adds whatever is missing and leaves everything else alone, so it is safe
to run on every start. The flats, prices and streets are made up. Every row is marked `is_demo`,
and the site says so once, in one line.
Pins are approximate: district positions from OpenStreetMap (Nominatim, 2026-12-15, ODbL), pulled
toward the city centre, or a point near the centre where OpenStreetMap had no match.
"""

import argparse
import random
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_engine
from app.locations import CITIES, City
from app.models import Booking, Listing, Role, User, ViewingSlot, now
from app.routers.listings import apply_cost
from app.security import hash_password

# The .invalid domain is refused at registration and sign-in, so this account cannot be taken.
OWNER_EMAIL = "demo-catalogue@turaq.invalid"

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

STREETS = (
    "ул. Абая", "ул. Сатпаева", "ул. Гагарина", "ул. Мира", "ул. Толе би", "ул. Жамбыла",
    "ул. Байтурсынова", "ул. Достык", "ул. Победы", "ул. Школьная", "ул. Новая", "ул. Центральная",
    "ул. Молодёжная", "ул. Строителей", "ул. Тауке хана", "ул. Курмангазы",
)  # fmt: skip
_ROOM_WORD = {1: "Однокомнатная", 2: "Двухкомнатная", 3: "Трёхкомнатная", 4: "Четырёхкомнатная"}
_BUILDINGS = (
    ("Кирпичный дом", 1988, 2008),
    ("Панельный дом", 1976, 1995),
    ("Монолитный дом", 2012, 2023),
    ("Новостройка, жилой комплекс с закрытым двором", 2018, 2024),
    ("Дом после капитального ремонта", 1978, 1992),
)
_CONDITION = (
    "Свежий косметический ремонт.",
    "Евроремонт, окна заменены на пластиковые.",
    "Ремонт сделан два года назад, всё в хорошем состоянии.",
    "Дизайнерский ремонт, тёплые полы в санузле.",
    "Аккуратная квартира в жилом состоянии, стены обновлены.",
)
_FURNITURE = (
    "Есть кухонный гарнитур, холодильник, стиральная машина, шкаф и спальное место.",
    "Меблирована полностью: диван, кровать, шкаф-купе, кухня с техникой.",
    "Остаются кухня с техникой и встроенный шкаф; остальную мебель можно привезти свою.",
    "Из техники: холодильник, стиральная машина, телевизор и кондиционер.",
)
_OUTDOORS = (
    "Застеклённый балкон.",
    "Лоджия, окна во двор.",
    "Окна выходят в тихий двор.",
    "Просторный балкон с видом на двор.",
)
_BUILDING_PERKS = (
    "Подключён оптоволоконный интернет.",
    "Во дворе есть парковка.",
    "Домофон, чистый подъезд.",
    "Консьерж и видеонаблюдение во дворе.",
)
_AROUND = (
    "Рядом школа, детский сад и продуктовые магазины.",
    "Остановка общественного транспорта в пяти минутах пешком.",
    "В шаговой доступности парк, аптека и кофейни.",
    "Рядом торговый центр и поликлиника.",
    "Тихая улица, магазины и остановка у дома.",
)
_FLOORS = (5, 9, 12, 16)


@dataclass(frozen=True)
class DemoListing:
    title: str
    description: str
    city: str
    district: str
    address: str
    legacy_address: str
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


def _money(n: int) -> str:
    return f"{n:,}".replace(",", "\u00a0") + "\u00a0₸"


def _description(
    rng: random.Random,
    rooms: int,
    area: int,
    floor: int,
    floors: int,
    utilities: tuple[bool, int | None],
    deposit_months: float,
    commission: int,
) -> str:
    building, low, high = rng.choice(_BUILDINGS)
    year = rng.randint(low, high)
    if rooms == 0:
        layout = f"Студия {area} м², этаж {floor} из {floors}. Кухня-ниша, санузел раздельный."
    else:
        layout = (
            f"{_ROOM_WORD[rooms]} квартира, {area} м², этаж {floor} из {floors}. "
            f"{'Комнаты изолированные' if rooms > 1 else 'Кухня отдельная'}, "
            f"{'два санузла' if rooms >= 4 else 'санузел раздельный'}."
        )
    included, utilities_kzt = utilities
    if included:
        bills = "Коммунальные услуги входят в стоимость аренды."
    elif utilities_kzt is None:
        bills = "Сумму коммунальных платежей уточняйте у владельца."
    else:
        bills = (
            f"Коммунальные услуги оплачиваются по счётчикам, около {_money(utilities_kzt)} в месяц."
        )
    deposit = (
        "Залог не нужен."
        if deposit_months == 0
        else "Залог — половина месячной аренды."
        if deposit_months == 0.5
        else "Залог — одна месячная аренда."
    )
    fee = (
        "Без комиссии."
        if commission == 0
        else "Комиссия агента — половина месячной аренды."
        if commission == 50
        else "Комиссия агента — одна месячная аренда."
    )
    parts = [
        layout,
        f"{building}, {year} года постройки. {rng.choice(_CONDITION)}",
        rng.choice(_FURNITURE),
        f"{rng.choice(_OUTDOORS)} {rng.choice(_BUILDING_PERKS)}",
        rng.choice(_AROUND),
        f"{bills} {deposit} {fee} Сдаётся на длительный срок.",
    ]
    return "\n\n".join(parts)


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
            low, high = RENT[city.key][rooms]
            lo_m2, hi_m2 = AREA_M2[rooms]
            m2 = rng.randint(lo_m2, hi_m2)
            # The bigger the flat, the higher the rent within its range, with some scatter.
            share = (m2 - lo_m2) / max(1, hi_m2 - lo_m2) + rng.uniform(-0.18, 0.18)
            rent = round((low + (high - low) * min(1.0, max(0.0, share))) / 5) * 5 * 1000
            unknown = n % 7 in (2, 5)  # 20 of 70
            included = not unknown and n % 9 == 0
            utilities = None if unknown or included else rng.randint(*UTILITIES[rooms]) * 1000
            floors = rng.choice(_FLOORS)
            floor = rng.randint(2, floors)
            deposit_months = rng.choice((0, 0.5, 1, 1))
            commission = rng.choice((0, 0, 50, 100))
            lat, lng = PINS[(city.key, area.key)]
            kind = "Студия" if rooms == 0 else f"{rooms}-комнатная квартира"
            title = f"{kind}, {m2} м², {place}"
            if title in titles:
                title = f"{kind}, {m2} м², {floor}/{floors} этаж, {place}"
            titles.add(title)
            listings.append(
                DemoListing(
                    title=title,
                    description=_description(
                        rng,
                        rooms,
                        m2,
                        floor,
                        floors,
                        (included, utilities),
                        deposit_months,
                        commission,
                    ),
                    city=city.key,
                    district=area.key,
                    address=f"{STREETS[i % len(STREETS)]}, {5 + i * 2}",
                    legacy_address=f"Демо-адрес {i + 1}, дом не указан",
                    lat=round(lat + rng.uniform(-0.006, 0.006), 5),
                    lng=round(lng + rng.uniform(-0.008, 0.008), 5),
                    rooms=rooms,
                    area_m2=float(m2),
                    rent_kzt=rent,
                    utilities_included=included,
                    utilities_kzt=utilities,
                    deposit_kzt=int(rent * deposit_months),
                    commission_pct=commission,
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
    """Add missing demo listings and viewing times.

    A listing that already exists is left as it is, price and wording included, because this runs
    on every start. The one exception is a row still at its first-version placeholder address,
    which is brought up to date once.

    Returns how many listings and viewing times were added.
    """
    moment = moment or now()
    # One seeder at a time: two containers starting together must not both insert.
    db.execute(select(func.pg_advisory_xact_lock(1_413_829_169)))
    owner = _owner(db)
    # City and street identify a demo flat; the first version used a numbered placeholder address.
    mine = db.scalars(select(Listing).where(Listing.owner_id == owner.id))
    have = {(row.city, row.address): row for row in mine}
    added = slots = 0
    for demo in catalogue():
        listing = have.get((demo.city, demo.address)) or have.get((demo.city, demo.legacy_address))
        fields = {
            "title": demo.title,
            "description": demo.description,
            "address": demo.address,
            "district": demo.district,
            "lat": demo.lat,
            "lng": demo.lng,
            "rooms": demo.rooms,
            "area_m2": demo.area_m2,
            "rent_kzt": demo.rent_kzt,
            "utilities_included": demo.utilities_included,
            "utilities_kzt": demo.utilities_kzt,
            "deposit_kzt": demo.deposit_kzt,
            "commission_pct": demo.commission_pct,
            "is_demo": True,
        }
        if listing is None:
            created = moment - timedelta(hours=demo.age_hours)
            listing = Listing(
                owner_id=owner.id,
                city=demo.city,
                available_from=(moment + timedelta(days=demo.available_in_days)).date(),
                created_at=created,
                updated_at=created,
                **fields,
            )
            apply_cost(listing)
            db.add(listing)
            db.flush()
            added += 1
        elif listing.address == demo.legacy_address:
            for name, value in fields.items():
                setattr(listing, name, value)
            apply_cost(listing)
        else:
            listing.is_demo = True
        slots += _add_slots(db, listing, moment)
    db.commit()
    return added, slots


def purge(db: Session) -> tuple[int, int]:
    """Remove the demonstration listings. Returns (removed, kept).

    A demonstration listing that someone has booked a viewing of stays, with the booking.
    """
    db.execute(select(func.pg_advisory_xact_lock(1_413_829_169)))
    booked = select(ViewingSlot.listing_id).join(Booking, Booking.slot_id == ViewingSlot.id)
    demo = db.scalars(select(Listing).where(Listing.is_demo.is_(True))).all()
    keep = set(db.scalars(booked.where(ViewingSlot.listing_id.in_([x.id for x in demo]))))
    removed = 0
    for listing in demo:
        if listing.id not in keep:
            db.delete(listing)
            removed += 1
    db.flush()
    owner = db.scalar(select(User).where(User.email == OWNER_EMAIL))
    if owner and not db.scalar(
        select(func.count()).select_from(Listing).where(Listing.owner_id == owner.id)
    ):
        db.delete(owner)
    db.commit()
    return removed, len(keep)


def main() -> None:
    parser = argparse.ArgumentParser(description="The made-up demonstration catalogue")
    parser.add_argument("--purge", action="store_true", help="remove it instead of adding it")
    args = parser.parse_args()
    with Session(get_engine(), expire_on_commit=False) as db:
        if args.purge:
            removed, kept = purge(db)
            print(f"demo catalogue: {removed} listings removed, {kept} kept because of bookings")
            return
        if not get_settings().demo_visible:
            raise SystemExit(
                "demo catalogue: refused. This environment shows genuine listings only; "
                "set TURAQ_DEMO_CATALOGUE=true to add the made-up ones."
            )
        added, slots = seed(db)
    print(f"demo catalogue: {added} listings and {slots} viewing times added (made-up data)")


if __name__ == "__main__":
    main()
