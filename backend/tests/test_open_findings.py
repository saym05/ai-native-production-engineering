"""Regression tests for the findings left open by the 2026-12-12 audit (docs/security/AUDIT.md)."""

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.config import Settings
from app.db import get_engine
from app.models import Notification
from tests.conftest import auth_headers

Headers = dict[str, str]

LISTING: dict[str, Any] = {
    "title": "Two rooms near the metro",
    "city": "Almaty",
    "district": "Almaly",
    "address": "Abay ave 1",
    "rooms": 2,
    "area_m2": 50,
    "rent_kzt": 200000,
    "utilities_kzt": 20000,
    "deposit_kzt": 200000,
    "commission_pct": 0,
    "lat": 43.24,
    "lng": 76.9,
}


def make_listing(client: TestClient, lister: Headers, **over: Any) -> int:
    r = client.post("/api/v1/listings", json=LISTING | over, headers=lister)
    assert r.status_code == 201, r.text
    return int(r.json()["id"])


def add_slot(client: TestClient, lister: Headers, listing: int, minutes: int) -> Any:
    start = datetime.now(UTC) + timedelta(days=2, minutes=minutes)
    return client.post(
        f"/api/v1/listings/{listing}/slots",
        json={
            "starts_at": start.isoformat(),
            "ends_at": (start + timedelta(minutes=30)).isoformat(),
        },
        headers=lister,
    )


# R3
@pytest.mark.parametrize("env", ["dev", "prod", "base"])
def test_deployed_environment_refuses_the_public_default_secret(env: str) -> None:
    with pytest.raises(ValueError, match="TURAQ_JWT_SECRET"):
        Settings(env=env, jwt_secret="change-me-local-only")


# R5
def test_one_renter_cannot_take_every_slot(
    client: TestClient, lister: Headers, renter: Headers
) -> None:
    listing = make_listing(client, lister)
    slots = [add_slot(client, lister, listing, i * 60).json()["id"] for i in range(3)]
    codes = [client.post(f"/api/v1/slots/{s}/bookings", headers=renter).status_code for s in slots]
    assert codes == [201, 201, 409]


def test_owner_can_cancel_a_booking_on_their_listing(
    client: TestClient, lister: Headers, renter: Headers
) -> None:
    listing = make_listing(client, lister)
    slot = add_slot(client, lister, listing, 0).json()["id"]
    booking = client.post(f"/api/v1/slots/{slot}/bookings", headers=renter).json()["id"]
    stranger = auth_headers(client, "other@example.com", "lister")
    assert client.post(f"/api/v1/bookings/{booking}/cancel", headers=stranger).status_code == 404
    r = client.post(f"/api/v1/bookings/{booking}/cancel", headers=lister)
    assert r.status_code == 200
    assert r.json()["status"] == "cancelled"


# R6
def test_moving_the_price_up_and_down_alerts_once(
    client: TestClient, lister: Headers, renter: Headers
) -> None:
    listing = make_listing(client, lister)
    client.post(f"/api/v1/listings/{listing}/alerts", headers=renter)
    for rent in (190000, 200000, 190000, 200000, 190000):
        client.patch(f"/api/v1/listings/{listing}", json={"rent_kzt": rent}, headers=lister)
    with get_engine().connect() as conn:
        assert conn.scalar(select(func.count()).select_from(Notification)) == 1


# R7
def test_overlapping_slot_is_refused(client: TestClient, lister: Headers) -> None:
    listing = make_listing(client, lister)
    assert add_slot(client, lister, listing, 0).status_code == 201
    assert add_slot(client, lister, listing, 15).status_code == 409
    assert add_slot(client, lister, listing, 30).status_code == 201  # back to back is fine


# R8
@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/listings/99999999999",
        "/api/v1/listings?min_total=99999999999999999999",
        "/api/v1/listings?city=%00",
    ],
)
def test_out_of_range_input_is_not_a_server_error(client: TestClient, path: str) -> None:
    assert client.get(path).status_code in (404, 422)


def test_non_ascii_webhook_secret_is_rejected_cleanly(client: TestClient) -> None:
    r = client.post(
        "/api/v1/telegram/webhook",
        json={"update_id": 1},
        headers=[(b"X-Telegram-Bot-Api-Secret-Token", "é".encode("latin-1"))],
    )
    assert r.status_code == 401


# R9
def test_move_in_total_is_the_same_on_create_and_read(client: TestClient, lister: Headers) -> None:
    body = LISTING | {"rent_kzt": 100001, "commission_pct": 12.345}
    created = client.post("/api/v1/listings", json=body, headers=lister).json()
    read = client.get(f"/api/v1/listings/{created['id']}").json()
    assert created["cost"] == read["cost"]
