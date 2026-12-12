import secrets

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models import User
from app.schemas import LoginIn, Problem, RegisterIn, TelegramLinkOut, TokenOut, UserOut
from app.security import DB, CurrentUser, hash_password, issue_token, verify_password

router = APIRouter(prefix="/api/v1", tags=["auth"])


def user_out(u: User) -> UserOut:
    return UserOut(
        id=u.id,
        email=u.email,
        display_name=u.display_name,
        role=u.role,
        telegram_linked=u.telegram_chat_id is not None,
    )


@router.post(
    "/auth/register",
    status_code=201,
    response_model=UserOut,
    responses={409: {"model": Problem}},
    operation_id="register",
)
def register(body: RegisterIn, db: DB) -> UserOut:
    user = User(
        email=body.email.lower(),
        password_hash=hash_password(body.password),
        display_name=body.display_name,
        role=body.role,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered") from None
    return user_out(user)


@router.post(
    "/auth/login",
    response_model=TokenOut,
    responses={401: {"model": Problem}},
    operation_id="login",
)
def login(body: LoginIn, db: DB) -> TokenOut:
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    db.commit()  # give the connection back before waiting for a hashing slot
    if user is None or not verify_password(user.password_hash, body.password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")
    token, ttl = issue_token(user.id)
    return TokenOut(access_token=token, expires_in=ttl)


@router.get(
    "/me", response_model=UserOut, responses={401: {"model": Problem}}, operation_id="getMe"
)
def me(user: CurrentUser) -> UserOut:
    return user_out(user)


@router.post("/me/telegram-link", response_model=TelegramLinkOut, operation_id="createTelegramLink")
def telegram_link(user: CurrentUser, db: DB) -> TelegramLinkOut:
    code = secrets.token_urlsafe(12)
    user.telegram_link_code = code
    db.commit()
    return TelegramLinkOut(code=code, instructions=f"Send '/start {code}' to the Turaq bot.")
