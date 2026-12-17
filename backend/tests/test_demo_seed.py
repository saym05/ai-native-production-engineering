from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_engine
from app.demo_seed import COUNTS, OWNER_EMAIL, catalogue, purge, seed
from app.models import Listing, User, ViewingSlot, now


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
    assert all(i["demo"] is True for i in items)
    assert all("вымышлены" not in str(i["description"]) for i in items)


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


def test_descriptions_read_like_listings_and_differ_from_each_other() -> None:
    texts = [d.description for d in catalogue()]
    assert len(set(texts)) == 70
    for demo, text in zip(catalogue(), texts, strict=True):
        assert f"{int(demo.area_m2)} м²" in text
        assert "этаж" in text
        assert "Залог" in text
    # No stock lines that mark every flat the same way.
    assert not any("Демонстрационное" in t or "вымышлен" in t.lower() for t in texts)
    assert len({d.address for d in catalogue()}) >= 12
    keys = [(d.city, d.address) for d in catalogue()]
    assert len(set(keys)) == len(keys), "a city and address must identify one demo flat"


def test_genuine_listings_are_marked_as_such(client: TestClient, lister: dict[str, str]) -> None:
    mine = {
        "title": "Mine",
        "city": "Almaty",
        "address": "Street 1",
        "rent_kzt": 100_000,
        "rooms": 1,
    }
    body = client.post("/api/v1/listings", json=mine, headers=lister).json()
    assert body["demo"] is False
    run()
    demos = [i for i in everything(client) if i["demo"]]
    assert len(demos) == 70


def test_in_production_demonstration_listings_are_invisible_everywhere(
    client: TestClient, lister: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    mine = {
        "title": "Mine",
        "city": "Almaty",
        "address": "Street 1",
        "rent_kzt": 100_000,
        "rooms": 1,
    }
    own = client.post("/api/v1/listings", json=mine, headers=lister).json()["id"]
    run()
    demo_id = next(i["id"] for i in everything(client) if i["demo"])
    monkeypatch.setenv("TURAQ_ENV", "prod")
    get_settings.cache_clear()
    try:
        assert not get_settings().demo_visible
        found = everything(client)
        assert [i["id"] for i in found] == [own]
        assert client.get(f"/api/v1/listings/{demo_id}").status_code == 404
        assert client.get(f"/api/v1/listings/{demo_id}/price-insight").status_code == 404
        assert client.get(f"/api/v1/listings/{own}").status_code == 200
    finally:
        monkeypatch.undo()
        get_settings.cache_clear()


def test_the_flag_can_override_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TURAQ_ENV", "prod")
    monkeypatch.setenv("TURAQ_DEMO_CATALOGUE", "true")
    get_settings.cache_clear()
    try:
        assert get_settings().demo_visible
    finally:
        monkeypatch.undo()
        get_settings.cache_clear()


def test_demo_prices_never_set_the_benchmark_of_genuine_listings(
    client: TestClient, lister: dict[str, str]
) -> None:
    run()
    mine = {
        "title": "Mine",
        "city": "Almaty",
        "district": "Medeu",
        "address": "Street 1",
        "rent_kzt": 200_000,
        "rooms": 1,
        "utilities_included": True,
    }
    own = client.post("/api/v1/listings", json=mine, headers=lister).json()["id"]
    insight = client.get(f"/api/v1/listings/{own}/price-insight").json()
    assert insight["sample_size"] == 0


def test_purge_removes_the_made_up_catalogue_and_keeps_genuine_listings(
    client: TestClient, lister: dict[str, str]
) -> None:
    mine = {
        "title": "Mine",
        "city": "Almaty",
        "address": "Street 1",
        "rent_kzt": 100_000,
        "rooms": 1,
    }
    client.post("/api/v1/listings", json=mine, headers=lister)
    run()
    with Session(get_engine()) as db:
        assert purge(db) == (70, 0)
        assert db.scalar(select(func.count()).select_from(Listing)) == 1
        assert db.scalar(select(func.count()).where(User.email == OWNER_EMAIL)) == 0


def test_running_it_again_keeps_edits_made_to_a_demo_listing() -> None:
    run()
    with Session(get_engine()) as db:
        listing = db.scalars(select(Listing).order_by(Listing.id).limit(1)).one()
        listing.title = "Edited title"
        listing.description = "Edited description"
        listing.rent_kzt = 83_000
        listing.utilities_included = False
        listing.utilities_kzt = 17_000
        listing.monthly_total_kzt = 100_000
        listing.monthly_total_complete = True
        listing_id = listing.id
        db.commit()
    assert run() == (0, 0)
    with Session(get_engine()) as db:
        kept = db.get(Listing, listing_id)
        assert kept is not None
        assert kept.title == "Edited title"
        assert kept.description == "Edited description"
        assert (kept.rent_kzt, kept.utilities_kzt, kept.monthly_total_kzt) == (
            83_000,
            17_000,
            100_000,
        )


def test_a_first_version_row_is_brought_up_to_date_once() -> None:
    run()
    demo = catalogue()[0]
    with Session(get_engine()) as db:
        listing = db.scalars(
            select(Listing).where(Listing.city == demo.city, Listing.address == demo.address)
        ).one()
        listing.address = demo.legacy_address
        listing.title = "Placeholder"
        db.commit()
    assert run() == (0, 0)
    with Session(get_engine()) as db:
        upgraded = db.scalars(
            select(Listing).where(Listing.city == demo.city, Listing.address == demo.address)
        ).one()
        assert upgraded.title == demo.title
