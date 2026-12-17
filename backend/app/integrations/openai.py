"""OpenAI Responses API, used by the rental advisor. Off until TURAQ_OPENAI_API_KEY is set."""

import logging
import threading
from datetime import UTC, date, datetime
from functools import lru_cache
from typing import Any

from app.config import get_settings
from app.integrations.resilience import (
    CircuitBreaker,
    ExternalUnavailable,
    ResilientClient,
    RetryPolicy,
)

log = logging.getLogger("turaq.integrations")

# Reasoning tokens count against this too, so it is larger than the answer we ask for.
MAX_OUTPUT_TOKENS = 1200


class BudgetExhausted(Exception):
    """Today's spending ceiling is reached; no request was sent."""


def cost_usd(input_tokens: int, output_tokens: int) -> float:
    s = get_settings()
    return (
        input_tokens * s.openai_input_usd_per_mtok + output_tokens * s.openai_output_usd_per_mtok
    ) / 1_000_000


class DailyBudget:
    """Money the advisor may spend per UTC day, in this process. Resets on restart.

    The worst case is reserved before a request and replaced by the real usage after it. A request
    that fails keeps its reservation, because the provider may have billed it.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.reset()

    def reset(self) -> None:
        self._day: date | None = None
        self.spent = 0.0

    def reserve(self, amount: float, limit: float) -> None:
        with self._lock:
            today = datetime.now(UTC).date()
            if today != self._day:
                self._day, self.spent = today, 0.0
            if self.spent + amount > limit:
                raise BudgetExhausted
            self.spent += amount

    def settle(self, reserved: float, actual: float) -> None:
        with self._lock:
            self.spent = max(0.0, self.spent - reserved + actual)


budget = DailyBudget()


def _usage(body: Any) -> tuple[int, int] | None:
    try:
        usage = body["usage"]
        counts = usage["input_tokens"], usage["output_tokens"]
    except (KeyError, TypeError):
        return None
    if all(type(n) is int and n >= 0 for n in counts):
        return counts
    return None


def enabled() -> bool:
    s = get_settings()
    return bool(s.external_apis_enabled and s.ai_enabled and s.openai_api_key)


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
    """Raises ExternalUnavailable when off, unreachable, refused or empty, and BudgetExhausted."""
    if not enabled():
        raise ExternalUnavailable("openai: disabled")
    s = get_settings()
    # One token per byte overestimates the input; two attempts can both be billed.
    reserved = 2 * cost_usd(len((instructions + question).encode()), MAX_OUTPUT_TOKENS)
    budget.reserve(reserved, s.advisor_daily_usd)
    resp = client().request(
        "POST",
        "/responses",
        json={
            "model": s.openai_model,
            "instructions": instructions,
            "input": question,
            "max_output_tokens": MAX_OUTPUT_TOKENS,
            "reasoning": {"effort": "low"},
            "store": False,
        },
    )
    try:
        body = resp.json()
        if usage := _usage(body):
            spent = cost_usd(*usage)
            budget.settle(reserved, spent)
            log.info(
                "openai usage model=%s status=%s input_tokens=%d output_tokens=%d usd=%.6f",
                s.openai_model,
                resp.status_code,
                *usage,
                spent,
            )
        text = output_text(body)
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        raise ExternalUnavailable(f"openai: malformed answer ({type(exc).__name__})") from exc
    if not text:
        raise ExternalUnavailable("openai: empty answer")
    return text
