"""Price insight from comparable active listings (app/insight.py)."""

from fastapi.testclient import TestClient

from app.insight import MIN_SAMPLE, price_insight
from tests.helpers import Headers, make_listing

TOTALS = [200_000, 210_000, 220_000, 230_000, 240_000]


def test_median_percentile_and_rent_range() -> None:
    r = price_insight(220_000, True, 20_000, TOTALS, [])
    assert (r.status, r.scope, r.sample_size) == ("ok", "district", 5)
    assert r.median_total_kzt == 220_000
    assert r.percentile == 50  # two cheaper, one equal counted half, of five
    # middle half of the totals (210 000 to 230 000) minus this listing's utilities
    assert (r.suggested_rent_min_kzt, r.suggested_rent_max_kzt) == (190_000, 210_000)


def test_even_sample_and_extremes() -> None:
    six = [*TOTALS, 250_000]
    assert price_insight(100_000, True, 0, six, []).percentile == 0
    assert price_insight(900_000, True, 0, six, []).percentile == 100
    assert price_insight(100_000, True, 0, six, []).median_total_kzt == 225_000


def test_city_is_used_when_the_district_is_too_small() -> None:
    r = price_insight(220_000, True, 0, TOTALS[:2], TOTALS)
    assert (r.scope, r.sample_size) == ("city", 5)


def test_not_enough_data_below_the_threshold() -> None:
    short = TOTALS[: MIN_SAMPLE - 1]
    r = price_insight(220_000, True, 0, short, short)
    assert (r.status, r.sample_size) == ("not_enough_data", MIN_SAMPLE - 1)
    assert r.scope is None and r.median_total_kzt is None and r.suggested_rent_min_kzt is None


def test_unknown_utilities_give_no_percentile_and_no_rent_range() -> None:
    r = price_insight(200_000, False, None, TOTALS, [])
    assert r.median_total_kzt == 220_000
    assert r.percentile is None and r.suggested_rent_min_kzt is None


def test_endpoint_compares_only_like_active_listings(client: TestClient, lister: Headers) -> None:
    target = make_listing(client, lister, rent_kzt=200_000)
    url = f"/api/v1/listings/{target}/price-insight"
    for rent in (180_000, 190_000, 200_000, 210_000):
        make_listing(client, lister, rent_kzt=rent)
    assert client.get(url).json()["status"] == "not_enough_data"  # itself does not count

    # none of these may enter the sample
    make_listing(client, lister, rooms=3)
    make_listing(client, lister, city="Astana")
    make_listing(client, lister, utilities_kzt=None)
    archived = make_listing(client, lister)
    client.patch(f"/api/v1/listings/{archived}", json={"status": "archived"}, headers=lister)
    assert client.get(url).json()["sample_size"] == 4

    make_listing(client, lister, rent_kzt=220_000, district="Medeu")
    r = client.get(url).json()
    assert (r["status"], r["scope"], r["sample_size"]) == ("ok", "city", 5)
    assert r["median_total_kzt"] == 220_000
    make_listing(client, lister, rent_kzt=230_000, city="ALMATY", district="ALMALY")
    r = client.get(url).json()
    assert (r["scope"], r["sample_size"]) == ("district", 5)
    assert client.get("/api/v1/listings/999999/price-insight").status_code == 404
