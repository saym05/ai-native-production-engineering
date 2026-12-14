"""Older demo seed (30 listings over HTTP), kept because the 2026-12-15 screenshots came from it.

The current catalogue is `python -m app.demo_seed` in backend/. Demo data, not real inventory.
"""

import json
import secrets
import sys
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
DISTRICTS = ["Bostandyk", "Almaly", "Medeu", "Auezov"]


def call(path: str, body: dict[str, object], token: str | None = None) -> dict[str, object]:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(
        BASE + path, data=json.dumps(body).encode(), headers=headers, method="POST"
    )
    with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310 (local http only)
        result: dict[str, object] = json.load(response)
    return result


def main() -> None:
    email = f"demo-{secrets.token_hex(4)}@example.com"
    password = secrets.token_urlsafe(18)
    account = {"email": email, "password": password, "display_name": "Demo lister", "role": "lister"}
    call("/api/v1/auth/register", account)
    token = str(call("/api/v1/auth/login", {"email": email, "password": password})["access_token"])
    for i in range(30):  # enough per room count for the price insight (it needs 5)
        rooms = 1 + i % 3
        rent = 150_000 + (i % 10) * 15_000
        call(
            "/api/v1/listings",
            {
                "title": f"DEMO {rooms}-room flat, {DISTRICTS[i % 4]} #{i + 1}",
                "description": "Demonstration listing with made-up data. Not a real flat.",
                "city": "Almaty",
                "district": DISTRICTS[i % 4],
                "address": f"Demo street {i + 1}",
                "lat": 43.22 + (i % 4) * 0.01,
                "lng": 76.88 + (i % 3) * 0.02,
                "rooms": rooms,
                "area_m2": 30 + rooms * 15,
                "rent_kzt": rent,
                "utilities_included": i % 4 == 0,
                "utilities_kzt": None if i % 5 == 0 else 25_000,
                "deposit_kzt": rent,
                "commission_pct": 50 if i % 2 else 0,
            },
            token,
        )
    print("created 30 DEMO listings (made-up data)")


if __name__ == "__main__":
    main()
