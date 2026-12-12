"""Two-sided reviews of a completed viewing."""

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db import get_engine
from tests.conftest import auth_headers
from tests.helpers import Headers, book, completed_booking, make_listing

GOOD = {"rating": 5, "text": "On time and the flat matched the listing."}
OK = {"rating": 4, "text": "Polite visitor."}


def age_completion(booking: int, days: int) -> None:
    with get_engine().begin() as conn:
        conn.execute(
            text(
                "UPDATE bookings SET completed_at = now() - make_interval(days => :d) "
                "WHERE id = :id"
            ),
            {"d": days, "id": booking},
        )


def test_review_is_hidden_until_the_other_side_reviews(
    client: TestClient, lister: Headers, renter: Headers
) -> None:
    booking = completed_booking(client, lister, renter, make_listing(client, lister))
    url = f"/api/v1/bookings/{booking}/reviews"
    first = client.post(url, json=GOOD, headers=renter)
    assert first.status_code == 201, first.text
    assert first.json()["mine"]["rating"] == 5
    hidden = client.get(url, headers=lister).json()
    assert hidden["mine"] is None and hidden["theirs"] is None and hidden["can_review"] is True

    both = client.post(url, json=OK, headers=lister).json()
    assert both["theirs"]["text"] == GOOD["text"]
    assert client.get(url, headers=renter).json()["theirs"]["rating"] == 4


def test_after_14_days_the_review_is_shown_and_the_window_closes(
    client: TestClient, lister: Headers, renter: Headers
) -> None:
    booking = completed_booking(client, lister, renter, make_listing(client, lister))
    url = f"/api/v1/bookings/{booking}/reviews"
    client.post(url, json=GOOD, headers=renter)
    age_completion(booking, 13)
    assert client.get(url, headers=lister).json()["theirs"] is None
    age_completion(booking, 14)
    late = client.get(url, headers=lister).json()
    assert late["theirs"]["rating"] == 5 and late["can_review"] is False
    # Having read the other review, nobody can answer it with their own.
    assert client.post(url, json=OK, headers=lister).status_code == 409


def test_one_review_per_side_and_only_for_completed_viewings(
    client: TestClient, lister: Headers, renter: Headers
) -> None:
    listing = make_listing(client, lister)
    pending = book(client, lister, renter, listing, day=3)
    r = client.post(f"/api/v1/bookings/{pending}/reviews", json=GOOD, headers=renter)
    assert r.status_code == 409
    booking = completed_booking(client, lister, renter, listing)
    url = f"/api/v1/bookings/{booking}/reviews"
    assert client.post(url, json=GOOD, headers=renter).status_code == 201
    assert client.post(url, json=OK, headers=renter).status_code == 409
    stranger = auth_headers(client, "other@example.com", "renter")
    assert client.post(url, json=OK, headers=stranger).status_code == 404
    assert client.get(url, headers=stranger).status_code == 404


def test_rating_and_text_are_bounded(client: TestClient, lister: Headers, renter: Headers) -> None:
    booking = completed_booking(client, lister, renter, make_listing(client, lister))
    url = f"/api/v1/bookings/{booking}/reviews"
    for body in (
        {"rating": 0, "text": "x"},
        {"rating": 6, "text": "x"},
        {"rating": 3, "text": "   "},
        {"rating": 3, "text": "x" * 501},
    ):
        assert client.post(url, json=body, headers=renter).status_code == 422, body
