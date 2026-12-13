"""Google sign-in: OAuth 2.0 authorization code flow with PKCE (OpenID Connect).

Server-side only: the browser never loads a Google script. The ID token's RS256 signature is
checked against Google's published keys, then its issuer, audience, expiry and nonce.
"""

import base64
import hashlib
import secrets
from dataclasses import dataclass
from functools import lru_cache
from typing import Any
from urllib.parse import urlencode

import jwt

from app.config import get_settings
from app.integrations.resilience import (
    CircuitBreaker,
    ExternalUnavailable,
    ResilientClient,
    RetryPolicy,
)

ISSUERS = ("https://accounts.google.com", "accounts.google.com")
CALLBACK_PATH = "/api/v1/auth/google/callback"


@dataclass(frozen=True)
class GoogleIdentity:
    sub: str
    email: str
    name: str


class InvalidIdentity(Exception):
    """Google's answer does not prove a verified identity for this sign-in."""


def enabled() -> bool:
    s = get_settings()
    return bool(s.external_apis_enabled and s.google_client_id and s.google_client_secret)


def redirect_uri() -> str:
    return get_settings().public_url.rstrip("/") + CALLBACK_PATH


def pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(48)
    digest = hashlib.sha256(verifier.encode()).digest()
    return verifier, base64.urlsafe_b64encode(digest).rstrip(b"=").decode()


def authorization_url(state: str, nonce: str, challenge: str) -> str:
    s = get_settings()
    query = {
        "client_id": s.google_client_id,
        "redirect_uri": redirect_uri(),
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "nonce": nonce,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "prompt": "select_account",
    }
    return f"{s.google_auth_url}?{urlencode(query)}"


@lru_cache
def keys_client() -> ResilientClient:
    return ResilientClient(
        "google-keys",
        get_settings().google_keys_url,
        timeout_s=5.0,
        breaker=CircuitBreaker(3, 60.0),
    )


@lru_cache(maxsize=4)
def signing_keys() -> dict[str, jwt.PyJWK]:
    """Google's current keys by key id. Cached until a token names a key that is not here."""
    keys = keys_client().request("GET", "").json()["keys"]
    return {k["kid"]: jwt.PyJWK(k) for k in keys}


def verified_claims(id_token: str) -> dict[str, Any]:
    kid = jwt.get_unverified_header(id_token)["kid"]
    if kid not in signing_keys():
        signing_keys.cache_clear()  # Google rotates its keys
    claims: dict[str, Any] = jwt.decode(
        id_token,
        signing_keys()[kid],
        algorithms=["RS256"],
        audience=get_settings().google_client_id,
        issuer=ISSUERS,
        options={"require": ["exp", "iss", "aud", "sub"]},
    )
    return claims


@lru_cache
def token_client() -> ResilientClient:
    # Two attempts only: an authorization code is single-use.
    return ResilientClient(
        "google-oauth",
        get_settings().google_token_url,
        timeout_s=5.0,
        retry=RetryPolicy(attempts=2),
        breaker=CircuitBreaker(3, 60.0),
    )


def exchange_code(code: str, verifier: str, nonce: str) -> GoogleIdentity:
    """Raises ExternalUnavailable (provider down or refused) or InvalidIdentity."""
    if not enabled():
        raise ExternalUnavailable("google-oauth: disabled")
    s = get_settings()
    resp = token_client().request(
        "POST",
        "",
        data={
            "code": code,
            "client_id": s.google_client_id,
            "client_secret": s.google_client_secret,
            "redirect_uri": redirect_uri(),
            "grant_type": "authorization_code",
            "code_verifier": verifier,
        },
    )
    try:
        claims = verified_claims(resp.json()["id_token"])
        if claims["nonce"] != nonce:
            raise InvalidIdentity("nonce mismatch")
        if claims["email_verified"] is not True:
            raise InvalidIdentity("email not verified")
        email = str(claims["email"]).lower()
        return GoogleIdentity(
            sub=str(claims["sub"]), email=email, name=str(claims.get("name") or email)[:80]
        )
    except (KeyError, ValueError, jwt.PyJWTError) as exc:
        raise InvalidIdentity(f"malformed answer: {type(exc).__name__}") from exc
