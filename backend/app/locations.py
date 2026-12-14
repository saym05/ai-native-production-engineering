"""The one list of cities Turaq covers, with their districts or local areas.

Listings store the `key` (Latin, stable); names are for display. Sources, read on 2026-12-15:
- Almaty: ru.wikipedia.org/wiki/Алма-Ата (8 districts)
- Astana: ru.wikipedia.org/wiki/Астана and capital-realty.kz (blog, "luchshie rayony Astany 2026")
- Shymkent: ru.wikipedia.org/wiki/Шымкент (5 districts)
- Karaganda: 24.kz/ru/news/social/727797 and newtimes.kz/eksklyuziv/141657
- Aktobe: ru.wikipedia.org/wiki/Районы_Актобе
- Pavlodar has no city districts; local areas: 2gis.kz/pavlodar map entries (Дачный, Усольский)
  and a YouTube flat tour of the new Достык area
- Kaskelen is a small town; areas: 2gis.kz map addresses (Алтын ауыл) and
  vlast.kz/regiony/28341-gid-po-kaskelenu.html (Южный)
District names in Kazakh, and all local area names, still need a native speaker's review.
"""

from dataclasses import dataclass
from typing import Literal

AreaKind = Literal["district", "area"]


@dataclass(frozen=True)
class Name:
    key: str
    ru: str
    kk: str


@dataclass(frozen=True)
class City:
    key: str
    ru: str
    kk: str
    lat: float
    lng: float
    area_kind: AreaKind
    areas: tuple[Name, ...]


CITIES: tuple[City, ...] = (
    City(
        "Almaty",
        "Алматы",
        "Алматы",
        43.238,
        76.889,
        "district",
        (
            Name("Alatau", "Алатауский", "Алатау"),
            Name("Almaly", "Алмалинский", "Алмалы"),
            Name("Auezov", "Ауэзовский", "Әуезов"),
            Name("Bostandyk", "Бостандыкский", "Бостандық"),
            Name("Medeu", "Медеуский", "Медеу"),
            Name("Nauryzbay", "Наурызбайский", "Наурызбай"),
            Name("Turksib", "Турксибский", "Түрксіб"),
            Name("Zhetysu", "Жетысуский", "Жетісу"),
        ),
    ),
    City(
        "Astana",
        "Астана",
        "Астана",
        51.128,
        71.430,
        "district",
        (
            Name("Almaty", "Алматы", "Алматы"),
            Name("Baikonur", "Байконур", "Байқоңыр"),
            Name("Nura", "Нура", "Нұра"),
            Name("Saraishyk", "Сарайшык", "Сарайшық"),
            Name("Saryarka", "Сарыарка", "Сарыарқа"),
            Name("Yesil", "Есиль", "Есіл"),
        ),
    ),
    City(
        "Shymkent",
        "Шымкент",
        "Шымкент",
        42.315,
        69.590,
        "district",
        (
            Name("Abai", "Абайский", "Абай"),
            Name("Al-Farabi", "Аль-Фарабийский", "Әл-Фараби"),
            Name("Enbekshi", "Енбекшинский", "Еңбекші"),
            Name("Karatau", "Каратауский", "Қаратау"),
            Name("Turan", "Туранский", "Тұран"),
        ),
    ),
    City(
        "Karaganda",
        "Караганда",
        "Қарағанды",
        49.806,
        73.085,
        "district",
        (
            Name("Alikhan Bokeikhan", "имени Алихана Бокейхана", "Әлихан Бөкейхан"),
            Name("Kazybek Bi", "имени Казыбек би", "Қазыбек би"),
        ),
    ),
    City(
        "Aktobe",
        "Актобе",
        "Ақтөбе",
        50.283,
        57.167,
        "district",
        (Name("Almaty", "Алматы", "Алматы"), Name("Astana", "Астана", "Астана")),
    ),
    City(
        "Pavlodar",
        "Павлодар",
        "Павлодар",
        52.287,
        76.967,
        "area",
        (
            Name("Dachny", "Дачный", "Дачный"),
            Name("Dostyk", "Достык", "Достық"),
            Name("Usolsky", "Усольский", "Усольский"),
        ),
    ),
    City(
        "Kaskelen",
        "Каскелен",
        "Қаскелең",
        43.199,
        76.627,
        "area",
        (
            Name("Altyn Auyl", "Алтын ауыл", "Алтын ауыл"),
            Name("Yuzhny", "Южный", "Южный"),
        ),
    ),
)

_BY_NAME = {name.casefold(): city for city in CITIES for name in (city.key, city.ru, city.kk)}


def find_city(name: str) -> City | None:
    """A city by its key or its Russian or Kazakh name, in any letter case."""
    return _BY_NAME.get(name.strip().casefold())


def area_key(city: City, name: str) -> str:
    """The stored form of a district: its key when we know it, otherwise as written."""
    wanted = name.strip().casefold()
    for area in city.areas:
        if wanted in (area.key.casefold(), area.ru.casefold(), area.kk.casefold()):
            return area.key
    return name.strip()
