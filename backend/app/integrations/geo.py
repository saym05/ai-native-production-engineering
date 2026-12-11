"""OpenStreetMap Nominatim (geocoding) and Overpass (nearby places).

Usage policies: Nominatim allows at most 1 request/second and requires a real User-Agent;
both are honoured here (see _throttle). Results are cached in-process.
"""

import math
import threading
import time
from dataclasses import dataclass
from functools import lru_cache

from app.config import get_settings
from app.integrations.resilience import CircuitBreaker, ExternalUnavailable, ResilientClient

_lock = threading.Lock()
_last_call = 0.0


def _throttle(min_interval_s: float = 1.0) -> None:
    global _last_call
    with _lock:
        wait = _last_call + min_interval_s - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        _last_call = time.monotonic()


@lru_cache
def nominatim() -> ResilientClient:
    s = get_settings()
    return ResilientClient(
        "nominatim",
        s.nominatim_url,
        timeout_s=4.0,
        headers={"User-Agent": s.http_user_agent},
        breaker=CircuitBreaker(3, 60.0),
    )


@lru_cache
def overpass() -> ResilientClient:
    s = get_settings()
    return ResilientClient(
        "overpass",
        s.overpass_url,
        timeout_s=8.0,
        headers={"User-Agent": s.http_user_agent},
        breaker=CircuitBreaker(3, 60.0),
    )


@lru_cache(maxsize=2048)
def geocode(address: str, city: str) -> tuple[float, float] | None:
    """Return (lat, lng) or None if not found. Raises ExternalUnavailable on provider failure."""
    if not get_settings().external_apis_enabled:
        raise ExternalUnavailable("nominatim: disabled")
    _throttle()
    resp = nominatim().request(
        "GET",
        "/search",
        params={"q": f"{address}, {city}", "countrycodes": "kz", "format": "jsonv2", "limit": 1},
    )
    data = resp.json()
    if not data:
        return None
    return float(data[0]["lat"]), float(data[0]["lon"])


@dataclass(frozen=True)
class Place:
    name: str
    kind: str
    distance_m: int


def haversine_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6_371_000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


KINDS = {
    "university": "university",
    "college": "university",
    "bus_stop": "transit",
    "station": "transit",
    "supermarket": "grocery",
    "pharmacy": "pharmacy",
}


@lru_cache(maxsize=1024)
def nearby(lat: float, lng: float, radius_m: int = 1000) -> tuple[Place, ...]:
    if not get_settings().external_apis_enabled:
        raise ExternalUnavailable("overpass: disabled")
    q = (
        f"[out:json][timeout:7];("
        f'nwr(around:{radius_m},{lat},{lng})["amenity"~"university|college|pharmacy"];'
        f'nwr(around:{radius_m},{lat},{lng})["shop"="supermarket"];'
        f'nwr(around:{radius_m},{lat},{lng})["highway"="bus_stop"];'
        f'nwr(around:{radius_m},{lat},{lng})["railway"="station"];'
        f");out center 60;"
    )
    data = overpass().request("POST", "/interpreter", data={"data": q}).json()
    places: list[Place] = []
    for el in data.get("elements", []):
        tags = el.get("tags", {})
        tag = tags.get("amenity") or tags.get("shop") or tags.get("highway") or tags.get("railway")
        kind = KINDS.get(tag or "")
        plat = el.get("lat") or el.get("center", {}).get("lat")
        plng = el.get("lon") or el.get("center", {}).get("lon")
        if kind is None or plat is None or plng is None:
            continue
        places.append(Place(tags.get("name", kind), kind, round(haversine_m(lat, lng, plat, plng))))
    places.sort(key=lambda p: p.distance_m)
    return tuple(places[:20])
