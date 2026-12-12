"""OpenTelemetry traces, metrics and logs, plus JSON logs on stdout. No PII in log fields."""

import copy
import json
import logging
import os
import re
import socket
import sys
from typing import Any

from fastapi import FastAPI
from opentelemetry import metrics, trace
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor, RequestInfo
from opentelemetry.trace import Span, TracerProvider

from app.config import get_settings


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        ctx = trace.get_current_span().get_span_context()
        entry: dict[str, Any] = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
            "trace_id": format(ctx.trace_id, "032x") if ctx.is_valid else None,
            "span_id": format(ctx.span_id, "016x") if ctx.is_valid else None,
        }
        for key in ("user_id", "route", "status", "duration_ms"):
            if hasattr(record, key):
                entry[key] = getattr(record, key)
        if record.exc_info:
            entry["exc_type"] = record.exc_info[0].__name__ if record.exc_info[0] else None
        return json.dumps(entry)


class ExportHandler(logging.Handler):
    """Hands a copy of each record to the log exporter with the exception text removed.

    The OTLP handler would otherwise send exception messages and stack traces, which can hold
    values from a request (a database error quotes the row). Only the exception type leaves the
    process, as in the JSON on stdout.
    """

    def __init__(self, target: logging.Handler) -> None:
        super().__init__(target.level)
        self.target = target

    def emit(self, record: logging.LogRecord) -> None:
        # The exporter logs its own failures; forwarding them would loop.
        if record.name.startswith("opentelemetry"):
            return
        safe = copy.copy(record)
        safe.msg, safe.args = record.getMessage(), None
        if record.exc_info and record.exc_info[0]:
            safe.exc_type = record.exc_info[0].__name__
        safe.exc_info = safe.exc_text = safe.stack_info = None
        self.target.handle(safe)


# The Telegram Bot API carries the token in the URL path.
_BOT_TOKEN = re.compile(r"/bot[^/?#\s]+")


def _redact_span_url(span: Span, request: RequestInfo) -> None:
    url = str(request.url)
    safe = _BOT_TOKEN.sub("/bot[redacted]", url)
    if safe != url:  # both the old and the stable HTTP semantic convention names
        span.set_attribute("http.url", safe)
        span.set_attribute("url.full", safe)


def instrument_httpx(tracer_provider: TracerProvider | None = None) -> None:
    HTTPXClientInstrumentor().instrument(
        tracer_provider=tracer_provider, request_hook=_redact_span_url
    )


def setup_logging() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(logging.INFO)
    # httpx logs every request URL at INFO: that holds the bot token and searched addresses.
    logging.getLogger("httpx").setLevel(logging.WARNING)


def setup_otel(app: FastAPI | None) -> None:
    """`app` is None in the worker process, which serves no requests."""
    s = get_settings()
    if not s.otel_enabled:
        return
    from opentelemetry._logs import set_logger_provider
    from opentelemetry.exporter.otlp.proto.http._log_exporter import OTLPLogExporter
    from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
    from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
    from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
    from opentelemetry.sdk.metrics import MeterProvider
    from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor

    from app.db import get_engine

    # service.instance.id keeps series from each uvicorn worker / pod apart; without it two
    # workers push identical label sets and Prometheus sees counter resets.
    res = Resource.create(
        {
            "service.name": s.service_name,
            "service.instance.id": f"{socket.gethostname()}-{os.getpid()}",
            "deployment.environment": s.env,
        }
    )
    tp = TracerProvider(resource=res)
    tp.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(f"{s.otel_endpoint}/v1/traces")))
    trace.set_tracer_provider(tp)
    lp = LoggerProvider(resource=res)
    lp.add_log_record_processor(
        BatchLogRecordProcessor(OTLPLogExporter(f"{s.otel_endpoint}/v1/logs"))
    )
    set_logger_provider(lp)
    logging.getLogger().addHandler(ExportHandler(LoggingHandler(logger_provider=lp)))
    reader = PeriodicExportingMetricReader(
        OTLPMetricExporter(f"{s.otel_endpoint}/v1/metrics"), export_interval_millis=10_000
    )
    metrics.set_meter_provider(MeterProvider(resource=res, metric_readers=[reader]))
    if app is not None:
        FastAPIInstrumentor.instrument_app(app, excluded_urls="healthz,readyz")
    SQLAlchemyInstrumentor().instrument(engine=get_engine())
    instrument_httpx()
