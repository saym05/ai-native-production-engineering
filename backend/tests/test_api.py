"""API integration tests against a real PostgreSQL database."""

import threading
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import event, select

from app.db import get_session
from app.models import Listing, Notification
from tests.conftest import auth_headers
from tests.helpers import make_listing

ALMATY = {
    "city": "Almaty",
    "district": "Bostandyk",
    "address": "Abay 10",
    "lat": 43.238,
    "lng": 76.945,
}


def listing(client: TestClient, h: dict[str, str], **kw: object) -> dict:  # type: ignore[type-arg]
    body = {"title": "1-room near university", "rooms": 1, "rent_kzt": 200_000, **ALMATY, **kw}
    r = client.post("/api/v1/listings", json=body, headers=h)
    assert r.status_code == 201, r.text
    return r.json()  # type: ignore[no-any-return]


def future(hours: int) -> str:
    return (datetime.now(UTC) + timedelta(hours=hours)).isoformat()


def test_register_login_me(client: TestClient, renter: dict[str, str]) -> None:
    me = client.get("/api/v1/me", headers=renter).json()
    assert me["role"] == "renter" and me["telegram_linked"] is False


def test_duplicate_email_and_bad_login(client: TestClient, renter: dict[str, str]) -> None:
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "email": "Student@example.com",
            "password": "long-enough-pass",
            "display_name": "x",
            "role": "renter",
        },
    )
    assert dup.status_code == 409
    bad = client.post(
        "/api/v1/auth/login", json={"email": "student@example.com", "password": "wrong-password"}
    )
    assert bad.status_code == 401


def test_requires_auth_and_rejects_forged_token(client: TestClient) -> None:
    assert client.get("/api/v1/me").status_code == 401
    assert (
        client.get("/api/v1/me", headers={"Authorization": "Bearer abc.def.ghi"}).status_code == 401
    )


def test_renter_cannot_create_listing(client: TestClient, renter: dict[str, str]) -> None:
    r = client.post(
        "/api/v1/listings",
        json={"title": "x" * 5, "rooms": 1, "rent_kzt": 1, **ALMATY},
        headers=renter,
    )
    assert r.status_code == 403


def _assert_listing_area_rejected(client: TestClient, lister: dict[str, str], area_m2: int) -> None:
    body = {
        "title": "1-room near university",
        "rooms": 1,
        "rent_kzt": 200_000,
        "area_m2": area_m2,
        **ALMATY,
    }
    r = client.post("/api/v1/listings", json=body, headers=lister)
    assert r.status_code == 422, r.text
    errors = r.json()["detail"]
    assert [error["loc"] for error in errors] == [["body", "area_m2"]]
    assert errors[0]["input"] == area_m2


def test_create_listing_rejects_negative_area(client: TestClient, lister: dict[str, str]) -> None:
    _assert_listing_area_rejected(client, lister, -1)


def test_create_listing_rejects_zero_area(client: TestClient, lister: dict[str, str]) -> None:
    _assert_listing_area_rejected(client, lister, 0)


def test_create_listing_rejects_area_above_maximum(
    client: TestClient, lister: dict[str, str]
) -> None:
    _assert_listing_area_rejected(client, lister, 2001)


def test_create_listing_accepts_one_sqm(client: TestClient, lister: dict[str, str]) -> None:
    item = listing(client, lister, area_m2=1)
    assert item["id"] > 0
    assert item["area_m2"] == 1


def test_create_listing_accepts_maximum_area(client: TestClient, lister: dict[str, str]) -> None:
    item = listing(client, lister, area_m2=2000)
    assert item["id"] > 0
    assert item["area_m2"] == 2000


def test_cost_breakdown_in_response(client: TestClient, lister: dict[str, str]) -> None:
    item = listing(client, lister, utilities_kzt=30_000, deposit_kzt=200_000, commission_pct=50)
    assert item["cost"] == {
        "rent_kzt": 200_000,
        "utilities_included": False,
        "utilities_kzt": 30_000,
        "monthly_total_kzt": 230_000,
        "monthly_total_complete": True,
        "deposit_kzt": 200_000,
        "commission_pct": 50.0,
        "move_in_kzt": 530_000,
    }


def test_search_filters_by_total_not_rent(client: TestClient, lister: dict[str, str]) -> None:
    listing(
        client, lister, title="cheap rent, costly utilities", rent_kzt=180_000, utilities_kzt=60_000
    )
    listing(client, lister, title="all inclusive", rent_kzt=220_000, utilities_included=True)
    r = client.get("/api/v1/listings", params={"city": "almaty", "max_total": 230_000}).json()
    assert [i["title"] for i in r["items"]] == ["all inclusive"]
    assert r["total"] == 1


def test_search_rejects_inverted_total_range(client: TestClient) -> None:
    for minimum, maximum in ((250_000, 200_000), (1, 0)):
        r = client.get("/api/v1/listings", params={"min_total": minimum, "max_total": maximum})
        assert r.status_code == 422
        assert r.json() == {"detail": "min_total must not exceed max_total"}


def test_search_equal_total_bounds_match_exact_total(
    client: TestClient, lister: dict[str, str]
) -> None:
    make_listing(client, lister, rent_kzt=199_999)
    exact = make_listing(client, lister)
    make_listing(client, lister, rent_kzt=200_001)
    r = client.get("/api/v1/listings", params={"min_total": 220_000, "max_total": 220_000})
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 1
    assert [item["id"] for item in body["items"]] == [exact]
    assert body["items"][0]["cost"]["monthly_total_kzt"] == 220_000


def test_search_one_sided_total_bounds(client: TestClient, lister: dict[str, str]) -> None:
    lower = make_listing(client, lister, rent_kzt=180_000)
    upper = make_listing(client, lister)
    for params, expected in (({"min_total": 220_000}, upper), ({"max_total": 200_000}, lower)):
        r = client.get("/api/v1/listings", params=params)
        assert r.status_code == 200
        assert r.json()["total"] == 1
        assert [item["id"] for item in r.json()["items"]] == [expected]


def test_search_valid_total_range_without_matches(
    client: TestClient, lister: dict[str, str]
) -> None:
    make_listing(client, lister)
    for maximum in (0, 219_999):
        r = client.get("/api/v1/listings", params={"min_total": 0, "max_total": maximum})
        assert r.status_code == 200
        assert r.json() == {"items": [], "total": 0, "page": 1, "page_size": 20}


def test_search_invalid_total_parameters(client: TestClient) -> None:
    for field in ("min_total", "max_total"):
        for value in ("-1", "invalid"):
            r = client.get("/api/v1/listings", params={field: value})
            assert r.status_code == 422
            assert r.json()["detail"][0]["loc"] == ["query", field]


def test_search_sort_and_incomplete_flag(client: TestClient, lister: dict[str, str]) -> None:
    listing(client, lister, title="bbb", rent_kzt=300_000, utilities_included=True)
    listing(client, lister, title="aaa", rent_kzt=150_000)  # utilities unknown
    r = client.get("/api/v1/listings", params={"sort": "total_asc"}).json()
    assert [i["title"] for i in r["items"]] == ["aaa", "bbb"]
    only = client.get("/api/v1/listings", params={"complete_only": True}).json()
    assert [i["title"] for i in only["items"]] == ["bbb"]


def test_geo_search_radius_and_distance(client: TestClient, lister: dict[str, str]) -> None:
    listing(client, lister, title="near", lat=43.239, lng=76.946)
    listing(client, lister, title="far", lat=43.35, lng=77.10)
    r = client.get(
        "/api/v1/listings",
        params={"near_lat": 43.238, "near_lng": 76.945, "radius_km": 2, "sort": "distance"},
    ).json()
    assert [i["title"] for i in r["items"]] == ["near"]
    assert r["items"][0]["distance_km"] < 1


def test_only_owner_can_update(client: TestClient, lister: dict[str, str]) -> None:
    item = listing(client, lister)
    other = auth_headers(client, "other@example.com", "lister")
    r = client.patch(f"/api/v1/listings/{item['id']}", json={"rent_kzt": 1}, headers=other)
    assert r.status_code == 403


def test_price_drop_creates_one_notification_per_watcher(
    client: TestClient, lister: dict[str, str], renter: dict[str, str]
) -> None:
    item = listing(client, lister, utilities_included=True)
    assert client.post(f"/api/v1/listings/{item['id']}/alerts", headers=renter).status_code == 201
    assert client.post(f"/api/v1/listings/{item['id']}/alerts", headers=renter).status_code == 409
    client.patch(f"/api/v1/listings/{item['id']}", json={"rent_kzt": 250_000}, headers=lister)
    client.patch(f"/api/v1/listings/{item['id']}", json={"rent_kzt": 180_000}, headers=lister)
    for db in get_session():
        rows = db.scalars(select(Notification)).all()
        assert len(rows) == 1 and "180,000" in rows[0].payload


def test_booking_flow_and_double_booking(
    client: TestClient, lister: dict[str, str], renter: dict[str, str]
) -> None:
    item = listing(client, lister)
    slot = client.post(
        f"/api/v1/listings/{item['id']}/slots",
        json={"starts_at": future(24), "ends_at": future(25)},
        headers=lister,
    )
    assert slot.status_code == 201
    sid = slot.json()["id"]
    b = client.post(f"/api/v1/slots/{sid}/bookings", headers=renter)
    assert b.status_code == 201
    second = auth_headers(client, "second@example.com", "renter")
    assert client.post(f"/api/v1/slots/{sid}/bookings", headers=second).status_code == 409
    slots = client.get(f"/api/v1/listings/{item['id']}/slots").json()
    assert slots[0]["booked"] is True
    client.post(f"/api/v1/bookings/{b.json()['id']}/cancel", headers=renter)
    assert client.post(f"/api/v1/slots/{sid}/bookings", headers=second).status_code == 201


def test_concurrent_bookings_only_one_wins(client: TestClient, lister: dict[str, str]) -> None:
    item = listing(client, lister)
    sid = client.post(
        f"/api/v1/listings/{item['id']}/slots",
        json={"starts_at": future(48), "ends_at": future(49)},
        headers=lister,
    ).json()["id"]
    renters = [auth_headers(client, f"r{i}@example.com", "renter") for i in range(8)]
    codes: list[int] = []
    barrier = threading.Barrier(len(renters))

    def go(h: dict[str, str]) -> None:
        barrier.wait()
        codes.append(
            TestClient(client.app).post(f"/api/v1/slots/{sid}/bookings", headers=h).status_code
        )

    threads = [threading.Thread(target=go, args=(h,)) for h in renters]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(codes) == [201] + [409] * 7


def test_cannot_cancel_someone_elses_booking(
    client: TestClient, lister: dict[str, str], renter: dict[str, str]
) -> None:
    item = listing(client, lister)
    sid = client.post(
        f"/api/v1/listings/{item['id']}/slots",
        json={"starts_at": future(5), "ends_at": future(6)},
        headers=lister,
    ).json()["id"]
    bid = client.post(f"/api/v1/slots/{sid}/bookings", headers=renter).json()["id"]
    other = auth_headers(client, "x@example.com", "renter")
    assert client.post(f"/api/v1/bookings/{bid}/cancel", headers=other).status_code == 404


def test_past_or_inverted_slot_rejected(client: TestClient, lister: dict[str, str]) -> None:
    item = listing(client, lister)
    r = client.post(
        f"/api/v1/listings/{item['id']}/slots",
        json={"starts_at": future(5), "ends_at": future(4)},
        headers=lister,
    )
    assert r.status_code == 422


def test_nearby_degrades_when_provider_disabled(client: TestClient, lister: dict[str, str]) -> None:
    item = listing(client, lister)
    r = client.get(f"/api/v1/listings/{item['id']}/nearby").json()
    assert r == {"listing_id": item["id"], "available": False, "places": []}


def test_telegram_webhook_secret_and_linking(client: TestClient, renter: dict[str, str]) -> None:
    code = client.post("/api/v1/me/telegram-link", headers=renter).json()["code"]
    upd = {"message": {"text": f"/start {code}", "chat": {"id": 4242}}}
    assert client.post("/api/v1/telegram/webhook", json=upd).status_code == 401
    ok = client.post(
        "/api/v1/telegram/webhook",
        json=upd,
        headers={"X-Telegram-Bot-Api-Secret-Token": "test-webhook-secret"},
    )
    assert ok.status_code == 204
    assert client.get("/api/v1/me", headers=renter).json()["telegram_linked"] is True


def test_readiness_checks_database(client: TestClient) -> None:
    assert client.get("/readyz").json() == {"status": "ok"}


def test_unhandled_error_is_logged_with_route_and_status(caplog) -> None:  # type: ignore[no-untyped-def]
    """Regression for #41: failing requests must still produce an access-log line."""
    from fastapi import APIRouter

    from app.main import app

    boom = APIRouter()

    @boom.get("/api/v1/_test/boom")
    def _boom() -> None:
        raise RuntimeError("secret internals")

    app.include_router(boom)
    try:
        with caplog.at_level("INFO", logger="turaq.http"):
            r = TestClient(app, raise_server_exceptions=False).get("/api/v1/_test/boom")
        assert r.status_code == 500
        assert "secret internals" not in r.text
        rows = [rec for rec in caplog.records if rec.name == "turaq.http"]
        assert rows and getattr(rows[-1], "status", None) == 500
        assert getattr(rows[-1], "route", None) == "/api/v1/_test/boom"
    finally:
        app.router.routes[:] = [
            rt for rt in app.router.routes if getattr(rt, "path", "") != "/api/v1/_test/boom"
        ]


def test_geo_search_loads_only_the_requested_page(
    client: TestClient, lister: dict[str, str]
) -> None:
    """Regression for #54: geo search must paginate in SQL, not load every match into memory."""
    for i in range(5):
        listing(client, lister, title=f"geo {i}", lat=43.238 + i * 0.001, lng=76.945)
    loaded: list[int] = []

    def on_load(target: Listing, _context: object) -> None:
        loaded.append(target.id)

    event.listen(Listing, "load", on_load)
    try:
        body = client.get(
            "/api/v1/listings",
            params={
                "near_lat": 43.238,
                "near_lng": 76.945,
                "radius_km": 2,
                "sort": "distance",
                "page": 2,
                "page_size": 2,
            },
        ).json()
    finally:
        event.remove(Listing, "load", on_load)
    assert body["total"] == 5
    assert [i["title"] for i in body["items"]] == ["geo 2", "geo 3"]
    assert body["items"][0]["distance_km"] == 0.22
    assert len(loaded) <= 2


def test_patch_rejects_null_for_required_fields(client: TestClient, lister: dict[str, str]) -> None:
    """An explicit null in a PATCH must be a 422, not a database or arithmetic error."""
    item = listing(client, lister)
    safe = TestClient(client.app, raise_server_exceptions=False)
    for field in ("title", "description", "rent_kzt", "deposit_kzt", "commission_pct", "status"):
        r = safe.patch(f"/api/v1/listings/{item['id']}", json={field: None}, headers=lister)
        assert r.status_code == 422, f"{field}: {r.status_code} {r.text}"


def test_removing_utilities_amount_is_not_a_price_drop(
    client: TestClient, lister: dict[str, str], renter: dict[str, str]
) -> None:
    """The total shrinks because utilities became unknown; watchers must not be told it dropped."""
    item = listing(client, lister, utilities_kzt=40_000)
    client.post(f"/api/v1/listings/{item['id']}/alerts", headers=renter)
    r = client.patch(f"/api/v1/listings/{item['id']}", json={"utilities_kzt": None}, headers=lister)
    assert r.json()["cost"]["monthly_total_complete"] is False
    for db in get_session():
        assert db.scalars(select(Notification)).all() == []


def test_archived_listing_cannot_be_booked(
    client: TestClient, lister: dict[str, str], renter: dict[str, str]
) -> None:
    item = listing(client, lister)
    sid = client.post(
        f"/api/v1/listings/{item['id']}/slots",
        json={"starts_at": future(24), "ends_at": future(25)},
        headers=lister,
    ).json()["id"]
    client.patch(f"/api/v1/listings/{item['id']}", json={"status": "archived"}, headers=lister)
    r = client.post(f"/api/v1/slots/{sid}/bookings", headers=renter)
    assert r.status_code == 409
    assert r.json()["detail"] == "Listing is archived"
