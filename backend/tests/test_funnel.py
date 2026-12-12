"""First-party funnel: aggregate counters only, no identifiers (issue #46)."""

from datetime import UTC, date, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text, update

from app.db import get_engine, get_session
from app.funnel import limiter, report
from app.models import FunnelCount, PriceAlert, User
from tests.conftest import auth_headers


@pytest.fixture(autouse=True)
def _fresh_limiter() -> None:
    limiter.reset()


def today() -> date:
    return datetime.now(UTC).date()


def send(client: TestClient, event: str, **extra: object) -> int:
    return client.post("/api/v1/events", json={"event": event, **extra}).status_code


def rows() -> list[tuple[date, str, str, str, str, int]]:
    for db in get_session():
        found = db.scalars(select(FunnelCount).order_by(FunnelCount.event)).all()
        return [(r.day, r.event, r.source, r.medium, r.campaign, r.count) for r in found]
    return []


def test_events_are_counted_per_day_and_utm(client: TestClient) -> None:
    utm = {"utm_source": "share", "utm_medium": "copy", "utm_campaign": "listing_cost"}
    assert send(client, "visit", **utm) == 204
    assert send(client, "visit", **utm) == 204
    assert send(client, "search") == 204
    assert rows() == [
        (today(), "search", "direct", "none", "none", 1),
        (today(), "visit", "share", "copy", "listing_cost", 2),
    ]


def test_table_has_no_column_that_could_identify_a_person() -> None:
    assert {c.name for c in FunnelCount.__table__.columns} == {
        "day",
        "event",
        "source",
        "medium",
        "campaign",
        "count",
    }


def test_free_text_and_extra_fields_are_rejected(client: TestClient) -> None:
    assert send(client, "page_view") == 422
    assert send(client, "visit", utm_source="someone@example.com") == 422
    assert send(client, "visit", email="someone@example.com") == 422
    assert send(client, "visit", cohort=today().isoformat()) == 422
    assert rows() == []


def test_day7_return_is_counted_on_the_first_visit_day(client: TestClient) -> None:
    cohort = today() - timedelta(days=8)
    assert send(client, "return_d7", cohort=cohort.isoformat()) == 204
    assert [(r[0], r[1]) for r in rows()] == [(cohort, "return_d7")]
    for wrong in (None, today(), today() - timedelta(days=6), today() - timedelta(days=14)):
        extra = {} if wrong is None else {"cohort": wrong.isoformat()}
        assert send(client, "return_d7", **extra) == 422


def test_rate_limit_answers_429(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(limiter, "per_minute", 2)
    limiter.reset()
    assert [send(client, "visit") for _ in range(3)] == [204, 204, 429]


def test_report_counts_the_funnel_and_day7_retention(
    client: TestClient, lister: dict[str, str]
) -> None:
    for event, times in (("first_visit", 4), ("visit", 5), ("search", 3), ("detail", 2)):
        for _ in range(times):
            assert send(client, event) == 204
    assert send(client, "booking", utm_source="share") == 204

    listing = client.post(
        "/api/v1/listings",
        headers=lister,
        json={
            "title": "report listing",
            "city": "Almaty",
            "address": "Abay 1",
            "rooms": 1,
            "rent_kzt": 100_000,
            "lat": 43.2,
            "lng": 76.9,
        },
    ).json()
    watching = auth_headers(client, "watching@example.com", "renter")
    auth_headers(client, "gone@example.com", "renter")
    client.post(f"/api/v1/listings/{listing['id']}/alerts", headers=watching)
    old = datetime.now(UTC) - timedelta(days=10)
    with get_engine().begin() as conn:
        conn.execute(update(User).where(User.role == "renter").values(created_at=old))
        assert conn.execute(text("SELECT count(*) FROM price_alerts")).scalar() == 1

    for db in get_session():
        data = report(db, today() - timedelta(days=30), today())
    assert data.steps["direct"]["visit"] == 5
    assert data.steps["direct"]["search"] == 3
    assert data.steps["direct"]["detail"] == 2
    assert data.steps["share"]["booking"] == 1
    # Retention as defined in the PRD: renters older than 7 days who still have an active alert.
    assert (data.renters_d7, data.renters_d7_with_alert) == (2, 1)
    assert data.first_visits_in_mature_cohorts == 0  # today's visitors are not 14 days old yet
    assert PriceAlert.__tablename__ == "price_alerts"
