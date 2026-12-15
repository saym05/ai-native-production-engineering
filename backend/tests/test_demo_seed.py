from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_engine
from app.demo_seed import COUNTS, OWNER_EMAIL, catalogue, seed
from app.models import Listing, ViewingSlot, now


def run(days_later: int = 0) -> tuple[int, int]:
    with Session(get_engine()) as db:
        return seed(db, now() + timedelta(days=days_later))


def everything(client: TestClient, **params: str | int) -> list[dict[str, object]]:
    items: list[dict[str, object]] = []
    page = 1
    while True:
        body = client.get("/api/v1/listings", params={**params, "page": page}).json()
        items += body["items"]
        if len(items) >= body["total"]:
            return items
        page += 1


def test_the_catalogue_has_70_varied_listings_across_the_seven_cities(client: TestClient) -> None:
    assert run() == (70, 140)
    items = everything(client)
    assert len({i["title"] for i in items}) == len(items) == 70
    by_city = {c: sum(i["city"] == c for i in items) for c in COUNTS}
    assert by_city == COUNTS
    assert {i["rooms"] for i in items} == {0, 1, 2, 3, 4}
    assert len({i["created_at"] for i in items}) > 60
    assert all("вымышлены" in str(i["description"]) for i in items)


def test_monthly_total_is_rent_plus_utilities_and_unknown_is_never_zero(
    client: TestClient,
) -> None:
    run()
    items = everything(client)
    unknown = 0
    for item in items:
        cost = item["cost"]
        assert isinstance(cost, dict)
        rent, utilities = cost["rent_kzt"], cost["utilities_kzt"]
        if cost["utilities_included"]:
            assert cost["monthly_total_kzt"] == rent
        elif utilities is None:
            unknown += 1
            assert cost["monthly_total_complete"] is False
        else:
            assert utilities > 0
            assert cost["monthly_total_kzt"] == rent + utilities
    assert unknown == 20
    complete = everything(client, complete_only="true")
    assert len(complete) == 50


def test_prices_fit_their_region() -> None:
    totals: dict[str, list[int]] = {c: [] for c in COUNTS}
    for demo in catalogue():
        totals[demo.city].append(demo.rent_kzt + (demo.utilities_kzt or 0))
    for city in ("Almaty", "Astana"):
        assert min(totals[city]) >= 225_000 and max(totals[city]) >= 650_000 - 100_000
    for city in ("Shymkent", "Karaganda", "Aktobe", "Pavlodar", "Kaskelen"):
        assert 80_000 <= min(totals[city]) <= 130_000, city


def test_running_it_again_adds_nothing_and_leaves_other_listings_alone(
    client: TestClient, lister: dict[str, str]
) -> None:
    mine = {
        "title": "My own flat",
        "city": "Almaty",
        "address": "Street 1",
        "rent_kzt": 100_000,
        "rooms": 1,
        "lat": 43.2,
        "lng": 76.9,
    }
    assert client.post("/api/v1/listings", json=mine, headers=lister).status_code == 201
    run()
    assert run() == (0, 0)
    assert client.get("/api/v1/listings").json()["total"] == 71


def test_viewing_times_are_topped_up_once_the_old_ones_have_passed() -> None:
    run()
    assert run(days_later=30) == (0, 140)
    with Session(get_engine()) as db:
        assert db.scalar(select(func.count()).select_from(ViewingSlot)) == 280
        assert db.scalar(select(func.count()).select_from(Listing)) == 70


def test_nobody_can_register_as_the_demo_catalogue(client: TestClient) -> None:
    body = {
        "email": OWNER_EMAIL,
        "password": "long-enough-pass",
        "display_name": "x",
        "role": "lister",
    }
    assert client.post("/api/v1/auth/register", json=body).status_code == 422
