from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import update

from app.db import get_engine
from app.models import Listing
from app.routers import listings


@pytest.mark.parametrize(
    ("method", "suffix"), [("GET", "/slots"), ("GET", "/nearby"), ("POST", "/alerts")]
)
def test_a_hidden_demonstration_listing_answers_like_a_missing_one(
    client: TestClient,
    lister: dict[str, str],
    renter: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
    method: str,
    suffix: str,
) -> None:
    body = {"title": "Demo flat", "city": "Almaty", "address": "Abay 1", "rooms": 1}
    made = client.post("/api/v1/listings", headers=lister, json={**body, "rent_kzt": 200_000})
    assert made.status_code == 201, made.text
    listing_id = made.json()["id"]
    with get_engine().begin() as conn:
        conn.execute(update(Listing).where(Listing.id == listing_id).values(is_demo=True))
    monkeypatch.setattr(listings, "get_settings", lambda: SimpleNamespace(demo_visible=False))
    response = client.request(method, f"/api/v1/listings/{listing_id}{suffix}", headers=renter)
    assert response.status_code == 404
    assert response.json()["detail"] == "Listing not found"
