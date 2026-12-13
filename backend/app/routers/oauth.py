"""Sign in with Google. The session token returns to the frontend in the URL fragment, which
browsers never send to a server."""

import logging
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import APIRouter, Cookie, HTTPException, Query, status
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.config import get_settings
from app.integrations import google
from app.integrations.resilience import ExternalUnavailable
from app.models import Role, User
from app.schemas import AuthProvidersOut, Problem
from app.security import ALGO, DB, hash_password, issue_token

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
log = logging.getLogger("turaq.oauth")

FLOW_COOKIE = "turaq_google_flow"
FLOW_TTL = timedelta(minutes=10)
# A token with this audience is refused by the session check, and the reverse.
FLOW_AUDIENCE = "google-flow"


@router.get("/providers", response_model=AuthProvidersOut, operation_id="listAuthProviders")
def providers() -> AuthProvidersOut:
    return AuthProvidersOut(google=google.enabled())


@router.get(
    "/google/start",
    status_code=302,
    response_class=RedirectResponse,
    responses={503: {"model": Problem}},
    operation_id="startGoogleSignIn",
)
def start(role: Role = Role.renter) -> RedirectResponse:
    """`role` applies only when this sign-in creates a new account."""
    if not google.enabled():
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Google sign-in is not set up")
    state, nonce = secrets.token_urlsafe(24), secrets.token_urlsafe(24)
    verifier, challenge = google.pkce_pair()
    flow = jwt.encode(
        {
            "aud": FLOW_AUDIENCE,
            "state": state,
            "nonce": nonce,
            "verifier": verifier,
            "role": role.value,
            "exp": datetime.now(UTC) + FLOW_TTL,
        },
        get_settings().jwt_secret,
        algorithm=ALGO,
    )
    response = RedirectResponse(google.authorization_url(state, nonce, challenge), status_code=302)
    response.set_cookie(
        FLOW_COOKIE,
        flow,
        max_age=int(FLOW_TTL.total_seconds()),
        path="/api/v1/auth/google",
        httponly=True,
        samesite="lax",
        secure=get_settings().public_url.startswith("https://"),
    )
    return response


def _finish(fragment: str) -> RedirectResponse:
    base = get_settings().public_url.rstrip("/")
    response = RedirectResponse(f"{base}/login#{fragment}", status_code=302)
    response.delete_cookie(FLOW_COOKIE, path="/api/v1/auth/google")
    response.headers["Cache-Control"] = "no-store"
    return response


@router.get(
    "/google/callback",
    status_code=302,
    response_class=RedirectResponse,
    operation_id="finishGoogleSignIn",
)
def callback(
    db: DB,
    code: Annotated[str, Query(max_length=2048)] = "",
    state: Annotated[str, Query(max_length=128)] = "",
    flow_cookie: Annotated[str | None, Cookie(alias=FLOW_COOKIE)] = None,
) -> RedirectResponse:
    """Every failure returns to the login page with an error code, never with details."""
    try:
        flow = jwt.decode(
            flow_cookie or "",
            get_settings().jwt_secret,
            algorithms=[ALGO],
            audience=FLOW_AUDIENCE,
        )
    except jwt.PyJWTError:
        return _finish("google_error=expired")
    if not code or not secrets.compare_digest(state.encode(), str(flow["state"]).encode()):
        return _finish("google_error=refused")
    try:
        who = google.exchange_code(code, flow["verifier"], flow["nonce"])
    except ExternalUnavailable as exc:
        log.warning("google sign-in unavailable: %s", exc)
        return _finish("google_error=unavailable")
    except google.InvalidIdentity as exc:
        log.warning("google sign-in refused: %s", exc)
        return _finish("google_error=refused")

    user = db.scalar(select(User).where(User.google_sub == who.sub))
    if user is None:
        # Never attach Google to an existing password account by email: registration does not
        # prove ownership of the address, so someone else may have created that account.
        if db.scalar(select(User.id).where(User.email == who.email)) is not None:
            return _finish("google_error=account_exists")
        db.commit()  # give the connection back before waiting for a hashing slot
        user = User(
            email=who.email,
            google_sub=who.sub,
            password_hash=hash_password(secrets.token_urlsafe(32)),  # nobody knows it
            display_name=who.name,
            role=Role(flow["role"]),
        )
        db.add(user)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            return _finish("google_error=refused")
    token, _ttl = issue_token(user.id)
    return _finish(f"google_token={token}")
