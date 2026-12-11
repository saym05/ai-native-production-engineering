"""Geo clients against recorded fixtures (no live network in CI)."""

import json
from pathlib import Path

import httpx
import pytest
import respx

from app.config import get_settings
from app.integrations import geo

FX = Path(__file__).parent / "fixtures"


@pytest.fixture(autouse=True)
def _enable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "external_apis_enabled", True)
    monkeypatch.setattr(geo, "_throttle", lambda *a: None)
    geo.geocode.cache_clear()
    geo.nearby.cache_clear()
    geo.nominatim().breaker.record_success()
    geo.overpass().breaker.record_success()


@respx.mock
def test_geocode_parses_first_hit_and_sends_user_agent() -> None:
    route = respx.get("https://nominatim.openstreetmap.org/search").mock(
        return_value=httpx.Response(
            200, json=json.loads((FX / "nominatim_search.json").read_text())
        )
    )
    assert geo.geocode("Abay 10", "Almaty") == (43.238, 76.945)
    req = route.calls.last.request
    assert "turaq" in req.headers["user-agent"]
    assert req.url.params["countrycodes"] == "kz"


@respx.mock
def test_geocode_not_found_returns_none() -> None:
    respx.get("https://nominatim.openstreetmap.org/search").mock(
        return_value=httpx.Response(200, json=[])
    )
    assert geo.geocode("nowhere", "Almaty") is None


@respx.mock
def test_nearby_classifies_and_sorts() -> None:
    respx.post("https://overpass-api.de/api/interpreter").mock(
        return_value=httpx.Response(200, json=json.loads((FX / "overpass_nearby.json").read_text()))
    )
    places = geo.nearby(43.238, 76.945)
    assert [p.kind for p in places] == ["grocery", "transit", "university"]
    assert places[0].distance_m < places[-1].distance_m


def test_haversine_known_distance() -> None:
    assert abs(geo.haversine_m(43.238, 76.945, 43.248, 76.945) - 1112) < 5
