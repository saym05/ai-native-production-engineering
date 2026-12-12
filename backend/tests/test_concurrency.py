"""Behaviour when more requests arrive than there are database connections (#48)."""

from collections.abc import Iterator

import anyio
import pytest
from anyio import to_thread
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import db as db_module
from app.admission import gate
from app.config import get_settings
from app.main import app


@pytest.fixture
def tiny_pool(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Three connections, two admitted requests, so contention happens with a few requests."""
    engine = create_engine(get_settings().database_url, pool_size=3, max_overflow=0, pool_timeout=2)
    db_module.get_engine()
    monkeypatch.setattr(db_module, "_engine", engine)
    monkeypatch.setattr(db_module, "_session_factory", sessionmaker(engine, expire_on_commit=False))
    with gate.resized(2):
        yield
    engine.dispose()


def test_more_requests_than_connections_all_succeed(
    client: TestClient, renter: dict[str, str], tiny_pool: None
) -> None:
    """Sync dependencies hold a connection while the endpoint waits for a thread. With more
    threads than connections, every thread could block on the pool while the holders could not
    get a thread, until the pool timeout turned the requests into 500s."""
    codes: list[int] = []

    async def main() -> None:
        limiter = to_thread.current_default_thread_limiter()
        before = limiter.total_tokens
        limiter.total_tokens = 4
        try:
            transport = ASGITransport(app=app, raise_app_exceptions=False)
            async with AsyncClient(transport=transport, base_url="http://test") as ac:

                async def one() -> None:
                    codes.append((await ac.get("/api/v1/me", headers=renter)).status_code)

                async with anyio.create_task_group() as tg:
                    for _ in range(24):
                        tg.start_soon(one)
        finally:
            limiter.total_tokens = before

    anyio.run(main)
    assert codes == [200] * 24


def test_overload_is_refused_instead_of_queued_forever() -> None:
    codes: list[tuple[int, str | None]] = []

    async def main() -> None:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            with gate.resized(1, wait_seconds=0.05):
                async with gate.slot():  # the only slot is taken
                    r = await ac.get("/api/v1/listings")
                    codes.append((r.status_code, r.headers.get("retry-after")))
                    alive = await ac.get("/healthz")
                    codes.append((alive.status_code, None))

    anyio.run(main)
    assert codes == [(503, "1"), (200, None)]
