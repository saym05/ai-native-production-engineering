"""Sandbox deposit escrow: a state machine only, no money moves (app/escrow.py)."""

import threading
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.db import get_engine
from app.escrow import TRANSITIONS, DepositAction, IllegalTransition, State, WrongParty, transition
from app.models import Side
from tests.conftest import auth_headers
from tests.helpers import Headers, book, completed_booking, make_listing

LEGAL = {
    (State.initiated, DepositAction.hold, Side.renter): State.held,
    (State.held, DepositAction.release, Side.renter): State.released_to_lister,
    (State.held, DepositAction.refund, Side.lister): State.refunded_to_renter,
    (State.held, DepositAction.dispute, Side.renter): State.disputed,
    (State.held, DepositAction.dispute, Side.lister): State.disputed,
    (State.disputed, DepositAction.resolve_release, Side.renter): State.resolved,
    (State.disputed, DepositAction.resolve_refund, Side.lister): State.resolved,
}


def test_every_combination_outside_the_table_is_refused() -> None:
    for state in State:
        for action in DepositAction:
            for side in Side:
                key = (state, action, side)
                if key in LEGAL:
                    assert transition(state, action, side) == LEGAL[key]
                else:
                    with pytest.raises((IllegalTransition, WrongParty)):
                        transition(state, action, side)
    assert {(s, a) for s, a, _ in LEGAL} == set(TRANSITIONS)


def key(headers: Headers, value: str | None = None) -> Headers:
    return headers | {"Idempotency-Key": value or str(uuid.uuid4())}


def act(client: TestClient, booking: int, who: Headers, action: str, k: str | None = None):  # type: ignore[no-untyped-def]
    return client.post(
        f"/api/v1/bookings/{booking}/deposit/transitions",
        json={"action": action},
        headers=key(who, k),
    )


def start(client: TestClient, booking: int, who: Headers, k: str | None = None):  # type: ignore[no-untyped-def]
    return client.post(f"/api/v1/bookings/{booking}/deposit", headers=key(who, k))


@pytest.fixture
def booking(client: TestClient, lister: Headers, renter: Headers) -> int:
    return completed_booking(client, lister, renter, make_listing(client, lister))


def test_dispute_and_resolution_are_logged(
    client: TestClient, lister: Headers, renter: Headers, booking: int
) -> None:
    created = start(client, booking, renter)
    assert created.status_code == 201, created.text
    body = created.json()
    assert (body["state"], body["amount_kzt"], body["sandbox"]) == ("initiated", 150_000, True)
    assert "no money" in body["notice"].lower()
    assert act(client, booking, renter, "hold").json()["state"] == "held"
    assert act(client, booking, lister, "release").status_code == 403
    assert act(client, booking, lister, "dispute").json()["state"] == "disputed"
    done = act(client, booking, renter, "resolve_release").json()
    assert (done["state"], done["resolution"]) == ("resolved", "released_to_lister")
    assert [e["to_state"] for e in done["events"]] == ["initiated", "held", "disputed", "resolved"]
    assert done["allowed_actions"] == []
    assert act(client, booking, lister, "refund").status_code == 409


def test_replaying_a_key_changes_nothing(client: TestClient, renter: Headers, booking: int) -> None:
    assert start(client, booking, renter, "start-key-1").status_code == 201
    again = start(client, booking, renter, "start-key-1")
    assert again.status_code == 201 and len(again.json()["events"]) == 1
    assert start(client, booking, renter, "start-key-2").status_code == 409

    first = act(client, booking, renter, "hold", "hold-key-1")
    replay = act(client, booking, renter, "hold", "hold-key-1")
    assert (first.status_code, replay.status_code) == (200, 200)
    assert len(replay.json()["events"]) == 2
    assert act(client, booking, renter, "release", "hold-key-1").status_code == 409
    missing = client.post(
        f"/api/v1/bookings/{booking}/deposit/transitions",
        json={"action": "release"},
        headers=renter,
    )
    assert missing.status_code == 422


def test_who_may_start_and_for_which_viewing(
    client: TestClient, lister: Headers, renter: Headers
) -> None:
    listing = make_listing(client, lister)
    pending = book(client, lister, renter, listing, day=3)
    assert start(client, pending, renter).status_code == 409
    done = completed_booking(client, lister, renter, listing)
    assert start(client, done, lister).status_code == 403
    stranger = auth_headers(client, "other@example.com", "renter")
    assert start(client, done, stranger).status_code == 404
    url = f"/api/v1/bookings/{done}/deposit"
    assert client.get(url, headers=renter).status_code == 404  # none yet
    assert start(client, done, renter).status_code == 201
    assert client.get(url, headers=lister).status_code == 200
    assert client.get(url, headers=stranger).status_code == 404

    free = completed_booking(
        client, lister, renter, make_listing(client, lister, deposit_kzt=0), day=4
    )
    assert start(client, free, renter).status_code == 409


def test_every_deposit_response_says_sandbox(
    client: TestClient, renter: Headers, booking: int
) -> None:
    url = f"/api/v1/bookings/{booking}/deposit"
    responses = [
        client.get(url),  # 401
        client.get(url, headers=renter),  # 404
        start(client, booking, renter),
    ]
    for r in responses:
        assert r.headers["x-turaq-sandbox"] == "no-money-moves", r.status_code


def test_event_log_cannot_be_rewritten(client: TestClient, renter: Headers, booking: int) -> None:
    start(client, booking, renter)
    for sql in ("UPDATE deposit_events SET action = 'x'", "DELETE FROM deposit_events"):
        with pytest.raises(DBAPIError, match="append-only"), get_engine().begin() as conn:
            conn.execute(text(sql))


def test_concurrent_release_and_refund_only_one_wins(
    client: TestClient, lister: Headers, renter: Headers, booking: int
) -> None:
    start(client, booking, renter)
    act(client, booking, renter, "hold")
    attempts = [(renter, "release"), (lister, "refund")] * 4
    codes: list[int] = []
    barrier = threading.Barrier(len(attempts))

    def go(who: Headers, action: str) -> None:
        barrier.wait()
        codes.append(act(TestClient(client.app), booking, who, action).status_code)

    threads = [threading.Thread(target=go, args=a) for a in attempts]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(codes) == [200] + [409] * 7
    events = client.get(f"/api/v1/bookings/{booking}/deposit", headers=renter).json()["events"]
    assert len(events) == 3
