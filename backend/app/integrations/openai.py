"""OpenAI Responses API, used by the rental advisor. Off until TURAQ_OPENAI_API_KEY is set."""

from functools import lru_cache
from typing import Any

from app.config import get_settings
from app.integrations.resilience import (
    CircuitBreaker,
    ExternalUnavailable,
    ResilientClient,
    RetryPolicy,
)

# Reasoning tokens count against this too, so it is larger than the answer we ask for.
MAX_OUTPUT_TOKENS = 1200


def enabled() -> bool:
    s = get_settings()
    return bool(s.external_apis_enabled and s.openai_api_key)


@lru_cache
def client() -> ResilientClient:
    s = get_settings()
    # Two attempts only: a repeated request can be billed again.
    return ResilientClient(
        "openai",
        s.openai_url,
        timeout_s=20.0,
        headers={"Authorization": f"Bearer {s.openai_api_key}"},
        retry=RetryPolicy(attempts=2),
        breaker=CircuitBreaker(3, 60.0),
    )


def output_text(body: dict[str, Any]) -> str:
    """The text of a Responses API result. Reasoning items carry no text for the reader."""
    parts = [
        str(part["text"])
        for item in body.get("output", [])
        if item.get("type") == "message"
        for part in item.get("content", [])
        if part.get("type") == "output_text"
    ]
    return "".join(parts).strip()


def answer(instructions: str, question: str) -> str:
    """Raises ExternalUnavailable when off, unreachable, refused or empty."""
    if not enabled():
        raise ExternalUnavailable("openai: disabled")
    resp = client().request(
        "POST",
        "/responses",
        json={
            "model": get_settings().openai_model,
            "instructions": instructions,
            "input": question,
            "max_output_tokens": MAX_OUTPUT_TOKENS,
            "reasoning": {"effort": "low"},
            "store": False,
        },
    )
    try:
        text = output_text(resp.json())
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        raise ExternalUnavailable(f"openai: malformed answer ({type(exc).__name__})") from exc
    if not text:
        raise ExternalUnavailable("openai: empty answer")
    return text
