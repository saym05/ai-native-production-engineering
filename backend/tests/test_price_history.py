from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import insert, update

from app.db import get_engine
from app.models import Listing, PriceChange
from app.routers import listings
from tests.helpers import Headers, make_listing


def test_price_history_empty_for_unchanged_listing(client: TestClient, lister: Headers) -> None:
    listing = make_listing(client, lister)
    response = client.get(f"/api/v1/listings/{listing}/price-history")
    assert response.status_code == 200
    assert response.json() == []


def test_price_history_returns_two_changes_oldest_first(
    client: TestClient, lister: Headers
) -> None:
    listing = make_listing(client, lister)
    other = make_listing(client, lister)
    for listing_id, rent in [(listing, 190_000), (other, 150_000), (listing, 180_000)]:
        response = client.patch(
            f"/api/v1/listings/{listing_id}", json={"rent_kzt": rent}, headers=lister
        )
        assert response.status_code == 200, response.text

    response = client.get(f"/api/v1/listings/{listing}/price-history")
    assert response.status_code == 200
    rows = response.json()
    assert len(rows) == 2
    for row in rows:
        assert set(row) == {"old_total_kzt", "new_total_kzt", "changed_at"}
    assert [(row["old_total_kzt"], row["new_total_kzt"]) for row in rows] == [
        (220_000, 210_000),
        (210_000, 200_000),
    ]
    first, second = [datetime.fromisoformat(row["changed_at"]) for row in rows]
    assert first.tzinfo is not None
    assert second.tzinfo is not None
    assert first <= second


def test_price_history_orders_equal_timestamps_by_id(client: TestClient, lister: Headers) -> None:
    listing = make_listing(client, lister)
    changed_at = datetime(2026, 12, 1, tzinfo=UTC)
    with get_engine().begin() as conn:
        conn.execute(
            insert(PriceChange),
            [
                {
                    "id": 2,
                    "listing_id": listing,
                    "old_total_kzt": 230_000,
                    "new_total_kzt": 220_000,
                    "changed_at": changed_at,
                },
                {
                    "id": 1,
                    "listing_id": listing,
                    "old_total_kzt": 240_000,
                    "new_total_kzt": 230_000,
                    "changed_at": changed_at,
                },
            ],
        )

    response = client.get(f"/api/v1/listings/{listing}/price-history")
    assert response.status_code == 200
    rows = response.json()
    assert [row["new_total_kzt"] for row in rows] == [230_000, 220_000]
    assert all(datetime.fromisoformat(row["changed_at"]) == changed_at for row in rows)


def test_price_history_unknown_listing_returns_404(client: TestClient) -> None:
    response = client.get("/api/v1/listings/999999/price-history")
    assert response.status_code == 404
    assert response.json()["detail"] == "Listing not found"


def test_price_history_hidden_demo_returns_404(
    client: TestClient, lister: Headers, monkeypatch: pytest.MonkeyPatch
) -> None:
    listing = make_listing(client, lister)
    with get_engine().begin() as conn:
        conn.execute(update(Listing).where(Listing.id == listing).values(is_demo=True))
    monkeypatch.setattr(listings, "get_settings", lambda: SimpleNamespace(demo_visible=False))
    response = client.get(f"/api/v1/listings/{listing}/price-history")
    assert response.status_code == 404
    assert response.json()["detail"] == "Listing not found"


def test_price_history_archived_listing_is_public(client: TestClient, lister: Headers) -> None:
    listing = make_listing(client, lister)
    url = f"/api/v1/listings/{listing}"
    response = client.patch(url, json={"status": "archived", "rent_kzt": 190_000}, headers=lister)
    assert response.status_code == 200, response.text
    response = client.get(f"{url}/price-history")
    assert response.status_code == 200
    rows = response.json()
    assert len(rows) == 1
    assert rows[0]["old_total_kzt"] == 220_000
    assert rows[0]["new_total_kzt"] == 210_000


def test_price_history_malformed_id_returns_422(client: TestClient) -> None:
    response = client.get("/api/v1/listings/invalid/price-history")
    assert response.status_code == 422
