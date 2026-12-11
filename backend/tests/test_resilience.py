import httpx
import pytest

from app.integrations.resilience import (
    CircuitBreaker,
    ExternalUnavailable,
    ResilientClient,
    RetryPolicy,
)


def make(handler, breaker: CircuitBreaker | None = None) -> ResilientClient:  # type: ignore[no-untyped-def]
    return ResilientClient(
        "t",
        "https://example.test",
        transport=httpx.MockTransport(handler),
        retry=RetryPolicy(attempts=3),
        breaker=breaker or CircuitBreaker(),
        sleep=lambda _s: None,
    )


def test_retries_503_then_succeeds() -> None:
    calls = []

    def h(req: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(503 if len(calls) < 3 else 200, json={"ok": True})

    assert make(h).request("GET", "/x").json() == {"ok": True}
    assert len(calls) == 3


def test_404_is_not_retried() -> None:
    calls = []

    def h(req: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(404)

    with pytest.raises(ExternalUnavailable):
        make(h).request("GET", "/x")
    assert len(calls) == 1


def test_timeout_is_retried_then_raises() -> None:
    def h(req: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("slow", request=req)

    with pytest.raises(ExternalUnavailable):
        make(h).request("GET", "/x")


def test_breaker_opens_and_half_opens() -> None:
    t = [0.0]
    br = CircuitBreaker(failure_threshold=2, reset_after_s=10, clock=lambda: t[0])
    c = make(lambda req: httpx.Response(500), br)
    for _ in range(2):
        with pytest.raises(ExternalUnavailable):
            c.request("GET", "/x")
    assert br.state == "open"
    with pytest.raises(ExternalUnavailable, match="circuit open"):
        c.request("GET", "/x")
    t[0] = 11
    assert br.state == "half_open"


def test_backoff_delay_is_bounded() -> None:
    p = RetryPolicy(base_delay_s=0.2, max_delay_s=1.0)
    assert all(0 <= p.delay(n) <= 1.0 for n in range(10))
