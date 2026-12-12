"""Telegram Bot API: send messages, verify webhook secret token."""

import hmac
from functools import lru_cache

from app.config import get_settings
from app.integrations.resilience import CircuitBreaker, ExternalUnavailable, ResilientClient


@lru_cache
def client() -> ResilientClient:
    s = get_settings()
    return ResilientClient(
        "telegram",
        f"{s.telegram_api_url}/bot{s.telegram_bot_token}",
        timeout_s=5.0,
        breaker=CircuitBreaker(5, 30.0),
    )


def enabled() -> bool:
    s = get_settings()
    return bool(s.telegram_bot_token) and s.external_apis_enabled


def send_message(chat_id: int, text: str) -> None:
    if not enabled():
        raise ExternalUnavailable("telegram: not configured")
    client().request("POST", "/sendMessage", json={"chat_id": chat_id, "text": text})


def verify_secret(header_value: str | None) -> bool:
    """Telegram sends X-Telegram-Bot-Api-Secret-Token on every webhook call."""
    expected = get_settings().telegram_webhook_secret
    # compare_digest rejects non-ASCII text, so compare bytes.
    return (
        bool(expected)
        and header_value is not None
        and hmac.compare_digest(header_value.encode(), expected.encode())
    )
