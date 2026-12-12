"""Viewing lifecycle (app/lifecycle.py) and the routes that drive it."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app.lifecycle import (
    BookingAction,
    IllegalTransition,
    Side,
    WrongParty,
    allowed_actions,
    transition,
)
from app.models import BookingStatus
from tests.conftest import auth_headers
from tests.helpers import Headers, book, make_listing, start_viewing

NOW = datetime(2026, 12, 12, 12, tzinfo=UTC)
PAST, FUTURE = NOW - timedelta(hours=1), NOW + timedelta(hours=1)
S = BookingStatus

LEGAL = {
    (S.confirmed, BookingAction.cancel, Side.renter, FUTURE): S.cancelled,
    (S.confirmed, BookingAction.cancel, Side.lister, FUTURE): S.cancelled,
    (S.confirmed, BookingAction.complete, Side.lister, PAST): S.completed,
    (S.confirmed, BookingAction.no_show, Side.lister, PAST): S.no_show,
}


def test_every_combination_outside_the_table_is_refused() -> None:
    for state in BookingStatus:
        for action in BookingAction:
            for side in Side:
                for start in (PAST, FUTURE):
                    key = (state, action, side, start)
                    if key in LEGAL:
                        assert transition(state, action, side, start, NOW) == LEGAL[key]
                    else:
                        with pytest.raises((IllegalTransition, WrongParty)):
                            transition(state, action, side, start, NOW)


def test_allowed_actions_follow_the_table() -> None:
    assert allowed_actions(S.confirmed, Side.renter, FUTURE, NOW) == [BookingAction.cancel]
    assert allowed_actions(S.confirmed, Side.renter, PAST, NOW) == []
    assert allowed_actions(S.confirmed, Side.lister, PAST, NOW) == [
        BookingAction.complete,
        BookingAction.no_show,
    ]
    assert allowed_actions(S.completed, Side.lister, PAST, NOW) == []


def test_completion_only_after_the_start_and_only_by_the_lister(
    client: TestClient, lister: Headers, renter: Headers
) -> None:
    booking = book(client, lister, renter, make_listing(client, lister))
    url = f"/api/v1/bookings/{booking}/complete"
    assert client.post(url, headers=lister).status_code == 409  # not started yet
    start_viewing(booking)
    assert client.post(url, headers=renter).status_code == 403
    stranger = auth_headers(client, "other@example.com", "lister")
    assert client.post(url, headers=stranger).status_code == 404
    done = client.post(url, headers=lister)
    assert done.status_code == 200, done.text
    assert done.json()["status"] == "completed"
    assert done.json()["completed_at"] is not None
    for action in ("complete", "no-show", "cancel"):
        r = client.post(f"/api/v1/bookings/{booking}/{action}", headers=lister)
        assert r.status_code == 409, action


def test_no_show_is_final(client: TestClient, lister: Headers, renter: Headers) -> None:
    booking = book(client, lister, renter, make_listing(client, lister))
    start_viewing(booking)
    assert client.post(f"/api/v1/bookings/{booking}/cancel", headers=renter).status_code == 409
    r = client.post(f"/api/v1/bookings/{booking}/no-show", headers=lister)
    assert r.json()["status"] == "no_show"
    assert client.post(f"/api/v1/bookings/{booking}/complete", headers=lister).status_code == 409


def test_cancelling_twice_is_refused(client: TestClient, lister: Headers, renter: Headers) -> None:
    booking = book(client, lister, renter, make_listing(client, lister))
    url = f"/api/v1/bookings/{booking}/cancel"
    assert client.post(url, headers=renter).status_code == 200
    assert client.post(url, headers=renter).status_code == 409


def test_both_sides_see_the_booking_with_their_own_actions(
    client: TestClient, lister: Headers, renter: Headers
) -> None:
    booking = book(client, lister, renter, make_listing(client, lister))
    start_viewing(booking)
    mine = client.get("/api/v1/me/bookings", headers=renter).json()
    assert [(b["id"], b["side"], b["allowed_actions"]) for b in mine] == [(booking, "renter", [])]
    theirs = client.get(f"/api/v1/bookings/{booking}", headers=lister).json()
    assert (theirs["side"], theirs["allowed_actions"]) == ("lister", ["complete", "no_show"])
    assert client.get("/api/v1/me/bookings", headers=lister).json()[0]["id"] == booking
    stranger = auth_headers(client, "other@example.com", "renter")
    assert client.get(f"/api/v1/bookings/{booking}", headers=stranger).status_code == 404
    assert client.get("/api/v1/me/bookings", headers=stranger).json() == []
