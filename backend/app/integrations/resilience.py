"""Timeouts, retries with exponential backoff + full jitter, and a circuit breaker.

Every external client in app/integrations goes through `ResilientClient.request`.
"""

import logging
import random
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field

import httpx

log = logging.getLogger("turaq.integrations")

RETRYABLE_STATUS = {429, 500, 502, 503, 504}


class ExternalUnavailable(Exception):
    """Raised when a provider is down, the breaker is open, or retries are exhausted."""


@dataclass
class CircuitBreaker:
    failure_threshold: int = 5
    reset_after_s: float = 30.0
    clock: Callable[[], float] = time.monotonic
    _failures: int = 0
    _opened_at: float | None = None
    _lock: threading.Lock = field(default_factory=threading.Lock)

    @property
    def state(self) -> str:
        with self._lock:
            if self._opened_at is None:
                return "closed"
            if self.clock() - self._opened_at >= self.reset_after_s:
                return "half_open"
            return "open"

    def allow(self) -> bool:
        return self.state != "open"

    def record_success(self) -> None:
        with self._lock:
            self._failures, self._opened_at = 0, None

    def record_failure(self) -> None:
        with self._lock:
            self._failures += 1
            if self._failures >= self.failure_threshold:
                self._opened_at = self.clock()


@dataclass
class RetryPolicy:
    attempts: int = 3
    base_delay_s: float = 0.2
    max_delay_s: float = 2.0

    def delay(self, attempt: int) -> float:
        cap = min(self.max_delay_s, self.base_delay_s * 2**attempt)
        return random.uniform(0, cap)  # noqa: S311  jitter, not crypto


@dataclass
class ResilientClient:
    name: str
    base_url: str
    timeout_s: float = 5.0
    headers: dict[str, str] = field(default_factory=dict)
    retry: RetryPolicy = field(default_factory=RetryPolicy)
    breaker: CircuitBreaker = field(default_factory=CircuitBreaker)
    transport: httpx.BaseTransport | None = None
    sleep: Callable[[float], None] = time.sleep

    def request(self, method: str, path: str, **kwargs: object) -> httpx.Response:
        if not self.breaker.allow():
            raise ExternalUnavailable(f"{self.name}: circuit open")
        last: Exception | None = None
        with httpx.Client(
            base_url=self.base_url,
            timeout=self.timeout_s,
            headers=self.headers,
            transport=self.transport,
        ) as client:
            for attempt in range(self.retry.attempts):
                try:
                    resp = client.request(method, path, **kwargs)  # type: ignore[arg-type]
                    if resp.status_code in RETRYABLE_STATUS:
                        raise httpx.HTTPStatusError(
                            "retryable", request=resp.request, response=resp
                        )
                    resp.raise_for_status()
                    self.breaker.record_success()
                    return resp
                except (httpx.TransportError, httpx.HTTPStatusError) as exc:
                    last = exc
                    retryable = not isinstance(exc, httpx.HTTPStatusError) or (
                        exc.response.status_code in RETRYABLE_STATUS
                    )
                    log.warning(
                        "%s attempt %d failed: %s", self.name, attempt + 1, type(exc).__name__
                    )
                    if not retryable:
                        break
                    if attempt + 1 < self.retry.attempts:
                        self.sleep(self.retry.delay(attempt))
        self.breaker.record_failure()
        raise ExternalUnavailable(f"{self.name}: {type(last).__name__}") from last
