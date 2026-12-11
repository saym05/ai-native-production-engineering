"""API integration tests against a real PostgreSQL database."""

import threading
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db import get_session
from app.models import Notification
from tests.conftest import auth_headers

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
