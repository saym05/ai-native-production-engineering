"""Golden cases for the rental advisor, run in CI without calling a model.

They fix what the model is given for each case: the computed money facts, whether utilities are
known, whether the listing is a demonstration one, the answer language, and that user-written text
stays out of the instructions. They say nothing about the quality of a real model's answers.
"""

import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db import get_engine
from app.models import Listing
from app.routers.advisor import LANGUAGES
from tests.conftest import auth_headers
from tests.test_advisor import Provider, provider  # noqa: F401  provider is a fixture

CASES: list[dict[str, Any]] = json.loads(
    (Path(__file__).parent / "fixtures" / "advisor_golden.json").read_text(encoding="utf-8")
)


@pytest.mark.parametrize("case", CASES, ids=lambda c: str(c["id"]))
def test_golden_case(
    case: dict[str, Any],
    client: TestClient,
    lister: dict[str, str],
    provider: Provider,  # noqa: F811
) -> None:
    created = client.post("/api/v1/listings", json=case["listing"], headers=lister)
    assert created.status_code == 201, created.text
    listing_id = created.json()["id"]
    if case["demo"]:
        with Session(get_engine()) as db:
            row = db.get(Listing, listing_id)
            assert row is not None
            row.is_demo = True
            db.commit()

    answer = client.post(
        f"/api/v1/listings/{listing_id}/advisor",
        json={"question": case["question"], "language": case["language"]},
        headers=auth_headers(client, "golden@example.com", "renter"),
    )
    assert answer.status_code == 200, answer.text

    sent = json.loads(provider.requests[0].content)
    instructions = sent["instructions"]
    head, _, question = sent["input"].partition("\n\nRENTER'S QUESTION:\n")
    facts = json.loads(head.removeprefix("FACTS:\n"))

    assert question == case["question"]
    assert f"Answer in {LANGUAGES[case['language']]}" in instructions
    assert case["question"] not in instructions
    if description := case["listing"].get("description"):
        assert facts["lister_description"] == description
        assert description not in instructions
    assert facts["demonstration_listing"] is case["demo"]
    assert facts["city"] == case["listing"]["city"]
    for key, value in case["expect"].items():
        assert facts["cost"][key] == value, key
    for private in ("Hidden street", "golden@example.com", "landlord@example.com"):
        assert private not in sent["input"]
