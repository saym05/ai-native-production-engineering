import pytest
from fastapi.testclient import TestClient
from sqlalchemy import update

from app.db import get_engine
from app.models import Listing
from tests.conftest import auth_headers

PHONE = "+77011234567"
CONTACT = {"name": "Aigerim", "phone": "+7 (701) 123-45-67", "consent": True}
Headers = dict[str, str]


@pytest.fixture
def listing_id(client: TestClient, lister: Headers) -> int:
    r = client.post(
        "/api/v1/listings",
        headers=lister,
        json={
            "title": "Flat by the park",
            "city": "Almaty",
            "address": "Abay 1",
            "rooms": 1,
            "rent_kzt": 200_000,
            "utilities_included": True,
        },
    )
    assert r.status_code == 201, r.text
    return int(r.json()["id"])


def url(listing_id: int) -> str:
    return f"/api/v1/listings/{listing_id}/contact"


def test_no_number_is_shown_until_the_lister_adds_one(
    client: TestClient, renter: Headers, listing_id: int
) -> None:
    r = client.get(url(listing_id), headers=renter)
    assert r.json() == {"available": False, "demo": False, "name": None, "phone": None}


def test_owner_publishes_and_a_signed_in_renter_reads_it(
    client: TestClient, lister: Headers, renter: Headers, listing_id: int
) -> None:
    assert client.put(url(listing_id), headers=lister, json=CONTACT).status_code == 200
    r = client.get(url(listing_id), headers=renter)
    assert r.json() == {"available": True, "demo": False, "name": "Aigerim", "phone": PHONE}
    assert r.headers["cache-control"] == "no-store"


def test_reading_needs_an_account(client: TestClient, lister: Headers, listing_id: int) -> None:
    client.put(url(listing_id), headers=lister, json=CONTACT)
    assert client.get(url(listing_id)).status_code == 401


def test_number_is_not_in_search_or_listing_responses(
    client: TestClient, lister: Headers, listing_id: int
) -> None:
    client.put(url(listing_id), headers=lister, json=CONTACT)
    for path in ("/api/v1/listings", f"/api/v1/listings/{listing_id}"):
        text = client.get(path).text
        assert PHONE not in text
        assert "Aigerim" not in text


@pytest.mark.parametrize(
    "change",
    [{"consent": False}, {"phone": "87011234567"}, {"phone": "call me"}, {"name": "   "}],
)
def test_invalid_contact_is_refused(
    client: TestClient, lister: Headers, listing_id: int, change: dict[str, object]
) -> None:
    r = client.put(url(listing_id), headers=lister, json={**CONTACT, **change})
    assert r.status_code == 422


def test_only_the_owner_can_change_or_remove_it(
    client: TestClient, lister: Headers, renter: Headers, listing_id: int
) -> None:
    other = auth_headers(client, "other@example.com", "lister")
    for headers in (renter, other):
        assert client.put(url(listing_id), headers=headers, json=CONTACT).status_code == 403
        assert client.delete(url(listing_id), headers=headers).status_code == 403


def test_owner_can_remove_it(
    client: TestClient, lister: Headers, renter: Headers, listing_id: int
) -> None:
    client.put(url(listing_id), headers=lister, json=CONTACT)
    assert client.delete(url(listing_id), headers=lister).status_code == 204
    assert client.get(url(listing_id), headers=renter).json()["available"] is False


def test_archived_listing_hides_it_from_everyone_but_the_owner(
    client: TestClient, lister: Headers, renter: Headers, listing_id: int
) -> None:
    client.put(url(listing_id), headers=lister, json=CONTACT)
    client.patch(f"/api/v1/listings/{listing_id}", headers=lister, json={"status": "archived"})
    assert client.get(url(listing_id), headers=renter).status_code == 404
    assert client.get(url(listing_id), headers=lister).json()["phone"] == PHONE


def test_demonstration_listing_shows_only_the_placeholder(
    client: TestClient, lister: Headers, renter: Headers, listing_id: int
) -> None:
    with get_engine().begin() as conn:
        conn.execute(
            update(Listing)
            .where(Listing.id == listing_id)
            .values(is_demo=True, contact_name="Stored", contact_phone=PHONE)
        )
    r = client.get(url(listing_id), headers=renter)
    assert r.json() == {
        "available": True,
        "demo": True,
        "name": None,
        "phone": "+7 000 000 00 00",
    }
    assert client.put(url(listing_id), headers=lister, json=CONTACT).status_code == 409
