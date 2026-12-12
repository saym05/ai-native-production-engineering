"""Logs sent to Loki carry the trace id and no exception text.

Run from the repository root:
    uv run --project backend python -m unittest discover -s scripts/ops/telemetry_tests
"""

from __future__ import annotations

import logging
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "backend"))

from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import InMemoryLogExporter, SimpleLogRecordProcessor
from opentelemetry.sdk.trace import TracerProvider

from app.telemetry import ExportHandler


class LogExportTest(unittest.TestCase):
    def setUp(self) -> None:
        self.exporter = InMemoryLogExporter()
        provider = LoggerProvider()
        provider.add_log_record_processor(SimpleLogRecordProcessor(self.exporter))
        self.log = logging.getLogger("turaq.test_export")
        self.log.propagate = False
        self.log.handlers = [ExportHandler(LoggingHandler(logger_provider=provider))]
        self.log.setLevel(logging.INFO)

    def test_exception_text_stays_in_the_process(self) -> None:
        tracer = TracerProvider().get_tracer("test")
        with tracer.start_as_current_span("request") as span:
            try:
                raise ValueError("duplicate key: someone@example.com")
            except ValueError:
                self.log.exception("unhandled %s", "error")
            trace_id = span.get_span_context().trace_id

        [data] = self.exporter.get_finished_logs()
        record = data.log_record
        self.assertEqual(record.body, "unhandled error")
        self.assertEqual(record.trace_id, trace_id)
        self.assertEqual(dict(record.attributes or {}).get("exc_type"), "ValueError")
        self.assertNotIn("someone@example.com", str(dict(record.attributes or {})))

    def test_exporter_own_errors_are_not_forwarded(self) -> None:
        handler = self.log.handlers[0]
        handler.handle(logging.makeLogRecord({"name": "opentelemetry.sdk", "msg": "failed"}))
        self.assertEqual(len(self.exporter.get_finished_logs()), 0)


if __name__ == "__main__":
    unittest.main()
