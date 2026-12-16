import os
from collections.abc import Iterator

os.environ["TURAQ_EXTERNAL_APIS_ENABLED"] = "false"
os.environ.setdefault("TURAQ_JWT_SECRET", "test-secret-not-used-anywhere-else")
os.environ.setdefault("TURAQ_TELEGRAM_WEBHOOK_SECRET", "test-webhook-secret")

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db import get_engine
from tests.isolation import install_guard, recheck

_TARGET = install_guard()

from app.main import app  # noqa: E402  Build the app only after installing the guard.

TABLES = (
    "funnel_counts, deposit_events, deposits, reviews, notifications, price_alerts, price_changes, "
    "bookings, viewing_slots, listings, users"
)


@pytest.fixture(scope="session", autouse=True)
def _migrate() -> None:
    recheck(_TARGET, get_engine())
    command.upgrade(Config(os.path.join(os.path.dirname(__file__), "..", "alembic.ini")), "head")


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    yield
    engine = get_engine()
    recheck(_TARGET, engine)
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {TABLES} RESTART IDENTITY CASCADE"))


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def auth_headers(client: TestClient, email: str, role: str) -> dict[str, str]:
    r = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "long-enough-pass",
            "display_name": email[:5],
            "role": role,
        },
    )
    assert r.status_code == 201, r.text
    t = client.post("/api/v1/auth/login", json={"email": email, "password": "long-enough-pass"})
    return {"Authorization": f"Bearer {t.json()['access_token']}"}


@pytest.fixture
def lister(client: TestClient) -> dict[str, str]:
    return auth_headers(client, "landlord@example.com", "lister")


@pytest.fixture
def renter(client: TestClient) -> dict[str, str]:
    return auth_headers(client, "student@example.com", "renter")
