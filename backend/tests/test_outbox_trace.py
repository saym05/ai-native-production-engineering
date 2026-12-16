"""One API request, one PostgreSQL write and one independent worker cycle."""

import logging
import threading

import pytest
from fastapi.testclient import TestClient
from opentelemetry import trace
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import notifications, worker
from app.db import get_engine
from app.models import Role, User
from tests.helpers import Headers, make_listing


def test_outbox_trace(
    client: TestClient,
    lister: Headers,
    renter: Headers,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    listing = make_listing(client, lister)
    client.post(f"/api/v1/listings/{listing}/alerts", headers=renter)
    with Session(get_engine()) as db:
        db.scalars(select(User).where(User.role == Role.renter)).one().telegram_chat_id = 9
        db.commit()
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    tracer = provider.get_tracer("test")
    monkeypatch.setattr(notifications, "tracer", tracer, raising=False)
    monkeypatch.setattr(worker.telegram, "enabled", lambda: True)
    monkeypatch.setattr(worker.telegram, "send_message", lambda *_: None)
    instrumentation = SQLAlchemyInstrumentor()
    instrumentation.instrument(engine=get_engine(), tracer_provider=provider)
    try:
        with (
            caplog.at_level(logging.INFO, logger="turaq.http"),
            tracer.start_as_current_span("request", kind=trace.SpanKind.SERVER) as span,
        ):
            response = client.patch(
                f"/api/v1/listings/{listing}", json={"rent_kzt": 150000}, headers=lister
            )
            assert response.status_code == 200
            parent = span.get_span_context()
        worker.run_once(threading.Event())
        spans = exporter.get_finished_spans()
        assert any(
            s.kind == trace.SpanKind.CLIENT and s.context and s.context.trace_id == parent.trace_id
            for s in spans
        )
        delivery = next(s for s in spans if s.name == "outbox.deliver")
        assert delivery.context and delivery.context.trace_id == parent.trace_id
        assert delivery.parent and delivery.parent.span_id == parent.span_id
        assert "payload" not in str(delivery.attributes)
        assert any(isinstance(getattr(r, "user_id", None), int) for r in caplog.records)
    finally:
        instrumentation.uninstrument()
        provider.shutdown()
