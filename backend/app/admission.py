"""Admit no more requests at once than the database pool can serve (#48).

A sync dependency checks a connection out and keeps it while the endpoint waits for a worker
thread. With more threads than connections, every thread can block on the pool while the holders
cannot get a thread. Waiting here, before any thread or connection is taken, rules that out.
"""

import asyncio
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager, contextmanager

from opentelemetry import metrics
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from app.config import get_settings

# Probes must answer while the API is busy, or Kubernetes restarts healthy pods.
EXEMPT_PATHS = frozenset({"/healthz", "/readyz"})


class Gate:
    def __init__(self, limit: int, wait_seconds: float) -> None:
        self._slots = asyncio.Semaphore(limit)
        self._wait_seconds = wait_seconds
        self.active = 0
        self.waiting = 0
        self.limit = limit

    @contextmanager
    def resized(self, limit: int, wait_seconds: float | None = None) -> Iterator[None]:
        """Temporarily change the limit (used by tests)."""
        before = self._slots, self._wait_seconds
        self._slots = asyncio.Semaphore(limit)
        if wait_seconds is not None:
            self._wait_seconds = wait_seconds
        try:
            yield
        finally:
            self._slots, self._wait_seconds = before

    @asynccontextmanager
    async def slot(self) -> AsyncIterator[None]:
        """Raises TimeoutError when no slot frees up in time."""
        slots = self._slots
        self.waiting += 1
        try:
            await asyncio.wait_for(slots.acquire(), self._wait_seconds)
        except TimeoutError:
            rejections.add(1)
            raise
        finally:
            self.waiting -= 1
        self.active += 1
        try:
            yield
        finally:
            self.active -= 1
            slots.release()


gate = Gate(get_settings().max_in_flight, get_settings().admission_wait_seconds)


meter = metrics.get_meter(__name__)
rejections = meter.create_counter("turaq_admission_rejections")
meter.create_observable_gauge(
    "turaq_admission_active", callbacks=[lambda _: [metrics.Observation(gate.active)]]
)
meter.create_observable_gauge(
    "turaq_admission_capacity", callbacks=[lambda _: [metrics.Observation(gate.limit)]]
)
meter.create_observable_gauge(
    "turaq_admission_waiting", callbacks=[lambda _: [metrics.Observation(gate.waiting)]]
)


class AdmissionMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"] in EXEMPT_PATHS:
            await self.app(scope, receive, send)
            return
        slot = gate.slot()
        try:
            await slot.__aenter__()
        except TimeoutError:
            busy = JSONResponse(
                {"detail": "Server is busy, try again"},
                status_code=503,
                headers={"Retry-After": "1"},
            )
            await busy(scope, receive, send)
            return
        try:
            await self.app(scope, receive, send)
        finally:
            await slot.__aexit__(None, None, None)
