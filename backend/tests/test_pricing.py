from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db import get_engine
from app.pricing import dynamic_rent
from tests.conftest import auth_headers
from tests.helpers import make_listing


def test_no_signal_leaves_the_base_rent() -> None:
    r = dynamic_rent(200_000, requests=0, comparable_requests=[0, 0, 0], days_on_market=3)
    assert (r.suggested_rent_kzt, r.total_percent, r.adjustments) == (200_000, 0, ())


def test_demand_above_the_comparables_raises_the_suggestion() -> None:
    r = dynamic_rent(200_000, requests=4, comparable_requests=[1, 2, 0, 1], days_on_market=3)
    assert r.suggested_rent_kzt == 210_000
    assert [(a.factor, a.percent) for a in r.adjustments] == [("high_demand", 5)]


def test_no_requests_while_others_get_them_and_a_stale_listing_lower_it_within_the_cap() -> None:
    r = dynamic_rent(200_000, requests=0, comparable_requests=[2, 3], days_on_market=90)
    assert r.total_percent == -10  # -5 and -6, capped
    assert r.suggested_rent_kzt == 180_000


def test_stale_listing_and_rounding_to_a_thousand() -> None:
    r = dynamic_rent(205_000, requests=0, comparable_requests=[], days_on_market=31)
    assert r.total_percent == -3
    assert r.suggested_rent_kzt == 199_000


def test_api_suggestion_follows_viewing_requests(
    client: TestClient, lister: dict[str, str], renter: dict[str, str]
) -> None:
    target = make_listing(client, lister, rent_kzt=200_000)
    others = [make_listing(client, lister, rent_kzt=200_000) for _ in range(5)]
    url = f"/api/v1/listings/{target}/price-insight"
    assert client.get(url).json()["dynamic"]["total_percent"] == 0

    starts = datetime.now(UTC) + timedelta(days=2)
    for i, listing in enumerate([target, target, target, others[0]]):
        slot = client.post(
            f"/api/v1/listings/{listing}/slots",
            json={
                "starts_at": (starts + timedelta(hours=i)).isoformat(),
                "ends_at": (starts + timedelta(hours=i, minutes=30)).isoformat(),
            },
            headers=lister,
        )
        assert slot.status_code == 201, slot.text
        who = renter if i == 0 else auth_headers(client, f"r{i}@example.com", "renter")
        booked = client.post(f"/api/v1/slots/{slot.json()['id']}/bookings", headers=who)
        assert booked.status_code == 201, booked.text

    body = client.get(url).json()["dynamic"]
    assert body["requests"] == 3
    assert body["adjustments"] == [{"factor": "high_demand", "percent": 5}]
    assert body["suggested_rent_kzt"] == 1000 * round(body["base_rent_kzt"] * 1.05 / 1000)

    with get_engine().begin() as conn:  # requests older than the window stop counting
        conn.execute(text("UPDATE bookings SET created_at = now() - interval '15 days'"))
    assert client.get(url).json()["dynamic"]["requests"] == 0


def test_no_dynamic_figure_without_enough_comparables(
    client: TestClient, lister: dict[str, str]
) -> None:
    only = make_listing(client, lister)
    assert client.get(f"/api/v1/listings/{only}/price-insight").json()["dynamic"] is None
