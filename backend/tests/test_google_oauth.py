"""Google sign-in against a recorded-shape token endpoint; no network."""

import json
import time
from collections.abc import Iterator
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from app.config import get_settings
from app.integrations import google
from app.integrations.resilience import CircuitBreaker, ResilientClient, RetryPolicy

CLIENT_ID = "test-client.apps.googleusercontent.com"
SIGNING_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
ATTACKER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
JWKS = {
    "keys": [
        json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(SIGNING_KEY.public_key())) | {"kid": "k1"}
    ]
}


class Provider:
    """Stands in for https://oauth2.googleapis.com/token."""

    def __init__(self) -> None:
        self.claims: dict[str, Any] = {}
        self.status = 200
        self.key = SIGNING_KEY
        self.requests: list[dict[str, list[str]]] = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(200, json=JWKS)
        self.requests.append(parse_qs(request.content.decode()))
        if self.status != 200:
            return httpx.Response(self.status, json={"error": "server_error"})
        token = jwt.encode(self.claims, self.key, "RS256", headers={"kid": "k1"})
        return httpx.Response(200, json={"id_token": token, "access_token": "unused"})


@pytest.fixture
def provider(monkeypatch: pytest.MonkeyPatch) -> Iterator[Provider]:
    settings = get_settings()
    monkeypatch.setattr(settings, "external_apis_enabled", True)
    monkeypatch.setattr(settings, "google_client_id", CLIENT_ID)
    monkeypatch.setattr(settings, "google_client_secret", "test-client-secret")
    fake = Provider()
    client = ResilientClient(
        "google-oauth",
        "https://oauth2.googleapis.com/token",
        transport=httpx.MockTransport(fake.handle),
        retry=RetryPolicy(attempts=2),
        breaker=CircuitBreaker(3, 60.0),
        sleep=lambda _s: None,
    )
    monkeypatch.setattr(google, "token_client", lambda: client)
    keys = ResilientClient(
        "google-keys",
        "https://www.googleapis.com/oauth2/v3/certs",
        transport=httpx.MockTransport(fake.handle),
    )
    monkeypatch.setattr(google, "keys_client", lambda: keys)
    google.signing_keys.cache_clear()
    yield fake


def sign_in(client: TestClient, provider: Provider, role: str = "renter", **claims: Any) -> str:
    """Run start and callback; return the URL fragment the browser ends up with."""
    started = client.get(f"/api/v1/auth/google/start?role={role}", follow_redirects=False)
    assert started.status_code == 302, started.text
    query = parse_qs(urlsplit(started.headers["location"]).query)
    provider.claims = {
        "iss": "https://accounts.google.com",
        "aud": CLIENT_ID,
        "exp": int(time.time()) + 300,
        "nonce": query["nonce"][0],
        "sub": "1234567890",
        "email": "Aigerim@example.com",
        "email_verified": True,
        "name": "Aigerim",
    } | claims
    done = client.get(
        f"/api/v1/auth/google/callback?code=abc&state={query['state'][0]}",
        follow_redirects=False,
    )
    assert done.status_code == 302, done.text
    return urlsplit(done.headers["location"]).fragment


def test_sign_in_creates_one_account_and_returns_a_working_session(
    client: TestClient, provider: Provider
) -> None:
    fragment = sign_in(client, provider, role="lister")
    assert fragment.startswith("google_token=")
    headers = {"Authorization": f"Bearer {fragment.removeprefix('google_token=')}"}
    me = client.get("/api/v1/me", headers=headers).json()
    assert (me["email"], me["role"]) == ("aigerim@example.com", "lister")
    sent = provider.requests[0]
    assert sent["grant_type"] == ["authorization_code"] and sent["code_verifier"][0]

    again = sign_in(client, provider, role="renter").removeprefix("google_token=")
    same = client.get("/api/v1/me", headers={"Authorization": f"Bearer {again}"}).json()
    assert (same["id"], same["role"]) == (me["id"], "lister")


def test_an_existing_password_account_is_not_taken_over(
    client: TestClient, provider: Provider, renter: dict[str, str]
) -> None:
    fragment = sign_in(client, provider, email="student@example.com")
    assert fragment == "google_error=account_exists"


@pytest.mark.parametrize(
    "bad",
    [
        {"aud": "another-app"},
        {"iss": "https://evil.example"},
        {"nonce": "replayed"},
        {"email_verified": False},
        {"exp": 1},
    ],
)
def test_wrong_claims_are_refused(
    client: TestClient, provider: Provider, bad: dict[str, Any]
) -> None:
    assert sign_in(client, provider, **bad) == "google_error=refused"


def test_a_token_signed_with_another_key_is_refused(client: TestClient, provider: Provider) -> None:
    provider.key = ATTACKER_KEY
    assert sign_in(client, provider) == "google_error=refused"


def test_forged_state_and_missing_cookie_are_refused_without_calling_google(
    client: TestClient, provider: Provider
) -> None:
    client.get("/api/v1/auth/google/start", follow_redirects=False)
    r = client.get("/api/v1/auth/google/callback?code=abc&state=forged", follow_redirects=False)
    assert r.headers["location"].endswith("google_error=refused")
    client.cookies.clear()
    r = client.get("/api/v1/auth/google/callback?code=abc&state=x", follow_redirects=False)
    assert r.headers["location"].endswith("google_error=expired")
    assert provider.requests == []


def test_provider_outage_degrades_to_password_login(client: TestClient, provider: Provider) -> None:
    provider.status = 503
    assert sign_in(client, provider) == "google_error=unavailable"
    assert len(provider.requests) == 2  # one retry


def test_the_flow_cookie_is_not_a_session_token(client: TestClient, provider: Provider) -> None:
    client.get("/api/v1/auth/google/start", follow_redirects=False)
    stolen = client.cookies.get("turaq_google_flow")
    r = client.get("/api/v1/me", headers={"Authorization": f"Bearer {stolen}"})
    assert r.status_code == 401


def test_without_credentials_the_button_is_off(client: TestClient) -> None:
    assert client.get("/api/v1/auth/providers").json() == {"google": False}
    assert client.get("/api/v1/auth/google/start").status_code == 503
