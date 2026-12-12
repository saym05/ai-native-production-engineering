"""Shared set-up for booking tests. Past viewings are made by moving the slot with SQL, because
the API refuses to create or book a slot in the past."""

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db import get_engine

Headers = dict[str, str]


def make_listing(client: TestClient, lister: Headers, **over: object) -> int:
    body = {
        "title": "Two rooms near the metro",
        "city": "Almaty",
        "district": "Almaly",
        "address": "Abay ave 1",
        "rooms": 2,
        "rent_kzt": 200_000,
        "utilities_kzt": 20_000,
        "deposit_kzt": 150_000,
        "lat": 43.24,
        "lng": 76.9,
    } | over
    r = client.post("/api/v1/listings", json=body, headers=lister)
    assert r.status_code == 201, r.text
    return int(r.json()["id"])


def book(client: TestClient, lister: Headers, renter: Headers, listing: int, day: int = 2) -> int:
    start = datetime.now(UTC) + timedelta(days=day)
    slot = client.post(
        f"/api/v1/listings/{listing}/slots",
        json={
            "starts_at": start.isoformat(),
            "ends_at": (start + timedelta(minutes=30)).isoformat(),
        },
        headers=lister,
    )
    assert slot.status_code == 201, slot.text
    r = client.post(f"/api/v1/slots/{slot.json()['id']}/bookings", headers=renter)
    assert r.status_code == 201, r.text
    return int(r.json()["id"])


def start_viewing(booking: int) -> None:
    """Move the booked slot so that it started an hour ago."""
    with get_engine().begin() as conn:
        conn.execute(
            text(
                "UPDATE viewing_slots SET starts_at = now() - interval '1 hour', "
                "ends_at = now() - interval '30 minutes' "
                "WHERE id = (SELECT slot_id FROM bookings WHERE id = :id)"
            ),
            {"id": booking},
        )


def completed_booking(
    client: TestClient, lister: Headers, renter: Headers, listing: int, day: int = 2
) -> int:
    booking = book(client, lister, renter, listing, day)
    start_viewing(booking)
    r = client.post(f"/api/v1/bookings/{booking}/complete", headers=lister)
    assert r.status_code == 200, r.text
    return booking
