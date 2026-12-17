import json
import unittest
from unittest.mock import Mock, patch
import responder
from test_responder import ALERT, CONFIG, Fake
import test_responder


class Delivery(unittest.TestCase):
    def test_phone_includes_assessment_and_trace(self):
        fake = Fake({"content": [{"type": "text", "text": "Scaled."}]})
        responder.handle_webhook(
            {"alerts": [ALERT]}, test_responder.ModelTest().config(), fake
        )
        text = next(
            json.loads(r.data)["text"]
            for r in fake.requests
            if "sendMessage" in r.full_url
        )
        for s in ("Scaled.", "abc123", "turaq-api", "Runbook", "Deployed:"):
            self.assertIn(s, text)

    @patch("time.sleep")
    def test_retry_transient(self, sleep):
        transport = Mock(
            side_effect=[
                TimeoutError(),
                {"ok": False, "error_code": 429, "parameters": {"retry_after": 2}},
                {"ok": True},
            ]
        )
        self.assertTrue(responder.send_phone("page", CONFIG, transport))
        self.assertEqual(3, transport.call_count)
        self.assertEqual(2, sleep.call_count)

    @patch("time.sleep")
    def test_permanent_and_exhaustion(self, sleep):
        for code, count in [(403, 1), (503, 3)]:
            transport = Mock(return_value={"ok": False, "error_code": code})
            self.assertFalse(responder.send_phone("page", CONFIG, transport))
            self.assertEqual(count, transport.call_count)
