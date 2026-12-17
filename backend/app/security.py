import threading
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_session
from app.models import Role, User

# Argon2id at the OWASP Password Storage Cheat Sheet minimum: 19 MiB, 2 passes, 1 lane. The
# library default (64 MiB per hash, unbounded across the request thread pool) got the API pods
# OOMKilled under concurrent registration. Old hashes carry their own parameters and still verify.
_hasher = PasswordHasher(memory_cost=19456, time_cost=2, parallelism=1)
# At most two hashes at a time per process, so hashing adds at most ~38 MiB per worker.
_hash_slots = threading.BoundedSemaphore(2)
_bearer = HTTPBearer(auto_error=False)
ALGO = "HS256"


def hash_password(password: str) -> str:
    with _hash_slots:
        return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        with _hash_slots:
            return _hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False


def issue_token(user: User) -> tuple[str, int]:
    s = get_settings()
    ttl = s.jwt_ttl_minutes * 60
    payload = {
        "sub": str(user.id),
        "ver": user.session_version,
        "exp": datetime.now(UTC) + timedelta(seconds=ttl),
    }
    return jwt.encode(payload, s.jwt_secret, algorithm=ALGO), ttl


def current_user(
    request: Request,
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    db: Annotated[Session, Depends(get_session)],
) -> User:
    unauthorized = HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
    if creds is None:
        raise unauthorized
    try:
        payload = jwt.decode(creds.credentials, get_settings().jwt_secret, algorithms=[ALGO])
        user = db.get(User, int(payload["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError):
        raise unauthorized from None
    if user is None or payload.get("ver", 0) != user.session_version:
        raise unauthorized
    request.state.user_id = user.id
    return user


def require_role(role: Role):  # type: ignore[no-untyped-def]
    def dep(user: Annotated[User, Depends(current_user)]) -> User:
        if user.role != role:
            raise HTTPException(status.HTTP_403_FORBIDDEN, f"Requires role {role.value}")
        return user

    return dep


CurrentUser = Annotated[User, Depends(current_user)]
Lister = Annotated[User, Depends(require_role(Role.lister))]
Renter = Annotated[User, Depends(require_role(Role.renter))]
DB = Annotated[Session, Depends(get_session)]
