"""Password recovery by e-mail.

A link carries a random token that works once and for a short time; only its hash is stored. The
answer never says whether an address has an account, and the mail is sent after the answer so that
the time taken says nothing either.
"""

import hashlib
import logging
import secrets
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, BackgroundTasks, HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_engine
from app.funnel import RateLimiter
from app.integrations import mail
from app.models import PasswordReset, User
from app.schemas import PasswordResetConfirmIn, PasswordResetRequestIn, Problem
from app.security import DB, hash_password

log = logging.getLogger("turaq.auth")
router = APIRouter(prefix="/api/v1/auth/password-reset", tags=["auth"])

LINKS_PER_ACCOUNT_HOUR = 3
limiter = RateLimiter(per_minute=30)

MAIL = {
    "ru": (
        "Turaq: новый пароль",
        "Чтобы задать новый пароль, откройте ссылку:\n\n{link}\n\n"
        "Она действует {minutes} минут и только один раз. Если вы не просили менять пароль, "
        "ничего делать не нужно.\n",
    ),
    "kk": (
        "Turaq: жаңа құпия сөз",
        "Жаңа құпия сөз орнату үшін сілтемені ашыңыз:\n\n{link}\n\n"
        "Ол {minutes} минут бойы және бір рет қана жұмыс істейді. Құпия сөзді өзгертуді "
        "сұрамаған болсаңыз, ештеңе істеудің қажеті жоқ.\n",
    ),
    "en": (
        "Turaq: a new password",
        "Open this link to set a new password:\n\n{link}\n\n"
        "It works once, for {minutes} minutes. If you did not ask for this, you can ignore it.\n",
    ),
}


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _throttle() -> None:
    if not limiter.allow():
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many requests")


def send_link(email: str, lang: str) -> None:
    """Runs after the response: find the account, store a token and mail the link."""
    s = get_settings()
    now = datetime.now(UTC)
    with Session(get_engine()) as db:
        # Locked, so that parallel requests cannot pass the hourly count together.
        user = db.scalar(select(User).where(User.email == email).with_for_update())
        if user is None:
            return
        recent = db.scalar(
            select(func.count())
            .select_from(PasswordReset)
            .where(
                PasswordReset.user_id == user.id,
                PasswordReset.created_at > now - timedelta(hours=1),
            )
        )
        if (recent or 0) >= LINKS_PER_ACCOUNT_HOUR:
            return
        token = secrets.token_urlsafe(32)
        db.add(
            PasswordReset(
                user_id=user.id,
                token_hash=_digest(token),
                expires_at=now + timedelta(minutes=s.password_reset_minutes),
            )
        )
        user_id = user.id
        db.commit()
    subject, body = MAIL[lang]
    # In the fragment, which browsers never send to a server or in a Referer header.
    link = f"{s.public_url.rstrip('/')}/reset-password#token={token}"
    try:
        mail.send(email, subject, body.format(link=link, minutes=s.password_reset_minutes))
    except mail.MailUnavailable as exc:
        log.warning("password reset mail for user %d not sent: %s", user_id, exc)


@router.post(
    "/request",
    status_code=202,
    responses={429: {"model": Problem}},
    operation_id="requestPasswordReset",
)
def request_reset(body: PasswordResetRequestIn, tasks: BackgroundTasks) -> None:
    _throttle()
    tasks.add_task(send_link, body.email.lower(), body.lang)


@router.post(
    "/confirm",
    status_code=204,
    responses={400: {"model": Problem}, 429: {"model": Problem}},
    operation_id="confirmPasswordReset",
)
def confirm_reset(body: PasswordResetConfirmIn, db: DB) -> None:
    _throttle()
    refused = HTTPException(status.HTTP_400_BAD_REQUEST, "This link is invalid or has expired")
    digest = _digest(body.token)
    usable = (
        PasswordReset.token_hash == digest,
        PasswordReset.used_at.is_(None),
        PasswordReset.expires_at > datetime.now(UTC),
    )
    if db.scalar(select(PasswordReset.id).where(*usable)) is None:
        raise refused
    db.commit()  # give the connection back before waiting for a hashing slot
    password_hash = hash_password(body.password)
    now = datetime.now(UTC)
    user_id = db.scalar(
        update(PasswordReset).where(*usable).values(used_at=now).returning(PasswordReset.user_id)
    )
    if user_id is None:  # used by a parallel request in the meantime
        raise refused
    db.execute(
        update(User)
        .where(User.id == user_id)
        .values(password_hash=password_hash, session_version=User.session_version + 1)
    )
    db.execute(
        update(PasswordReset)
        .where(PasswordReset.user_id == user_id, PasswordReset.used_at.is_(None))
        .values(used_at=now)
    )
    db.commit()
