from typing import Annotated, Any

from fastapi import APIRouter, Header, HTTPException, status
from sqlalchemy import select

from app.integrations import telegram
from app.integrations.resilience import ExternalUnavailable
from app.models import User
from app.security import DB

router = APIRouter(prefix="/api/v1", tags=["telegram"])


@router.post(
    "/telegram/webhook",
    status_code=204,
    operation_id="telegramWebhook",
    responses={401: {"description": "Bad secret token"}},
)
def webhook(
    update: dict[str, Any],
    db: DB,
    x_telegram_bot_api_secret_token: Annotated[str | None, Header()] = None,
) -> None:
    if not telegram.verify_secret(x_telegram_bot_api_secret_token):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Bad secret token")
    msg = update.get("message") or {}
    text, chat = str(msg.get("text", "")), (msg.get("chat") or {}).get("id")
    if not text.startswith("/start ") or not isinstance(chat, int):
        return
    code = text.removeprefix("/start ").strip()
    user = db.scalar(select(User).where(User.telegram_link_code == code))
    if user is None:
        return
    user.telegram_chat_id, user.telegram_link_code = chat, None
    db.commit()
    try:
        telegram.send_message(chat, "Turaq: price-drop alerts are now on for this chat.")
    except ExternalUnavailable:
        pass  # linking succeeded; the confirmation message is best effort
