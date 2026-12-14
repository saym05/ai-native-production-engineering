from fastapi.testclient import TestClient

from app.locations import CITIES

LISTING = {
    "title": "A flat",
    "address": "Street 1",
    "lat": 43.2,
    "lng": 76.9,
    "rooms": 1,
    "rent_kzt": 100_000,
}


def test_locations_lists_the_seven_cities(client: TestClient) -> None:
    body = client.get("/api/v1/locations").json()
    assert [c["key"] for c in body] == [
        "Almaty",
        "Astana",
        "Shymkent",
        "Karaganda",
        "Aktobe",
        "Pavlodar",
        "Kaskelen",
    ]
    assert {c["key"]: c["area_kind"] for c in body}["Pavlodar"] == "area"
    for city in body:
        keys = [a["key"] for a in city["areas"]]
        assert keys and len(keys) == len(set(keys))
        assert all(a["ru"] and a["kk"] for a in city["areas"])


def test_every_city_is_stored_by_its_key_and_found_by_any_of_its_names(
    client: TestClient, lister: dict[str, str]
) -> None:
    for city in CITIES:
        made = client.post("/api/v1/listings", json={**LISTING, "city": city.kk}, headers=lister)
        assert made.status_code == 201, made.text
        assert made.json()["city"] == city.key
    for city in CITIES:
        for name in (city.key, city.ru, city.kk.upper()):
            found = client.get("/api/v1/listings", params={"city": name}).json()
            assert [i["city"] for i in found["items"]] == [city.key], name
    assert client.get("/api/v1/listings").json()["total"] == len(CITIES)


def test_a_city_outside_the_list_is_refused(client: TestClient, lister: dict[str, str]) -> None:
    made = client.post("/api/v1/listings", json={**LISTING, "city": "Atlantis"}, headers=lister)
    assert made.status_code == 422


def test_a_known_district_is_stored_and_searched_by_its_key(
    client: TestClient, lister: dict[str, str]
) -> None:
    body = {**LISTING, "city": "Almaty", "district": "Бостандыкский"}
    made = client.post("/api/v1/listings", json=body, headers=lister)
    assert made.json()["district"] == "Bostandyk"
    for name in ("Bostandyk", "Бостандық", "бостандыкский"):
        found = client.get("/api/v1/listings", params={"city": "Almaty", "district": name})
        assert found.json()["total"] == 1, name
