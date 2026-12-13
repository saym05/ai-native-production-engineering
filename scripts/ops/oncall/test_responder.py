"""Tests for the on-call helper. No network: every request goes to a fake transport.

Run: python -m unittest discover -s scripts/ops/oncall
"""

from __future__ import annotations

import json
import re
import unittest
import urllib.request
from pathlib import Path
from typing import Any

import responder

ROOT = Path(__file__).resolve().parents[3]
CONFIG = responder.Config(
    prometheus="http://prom",
    loki="http://loki",
    tempo="http://tempo",
    kube="https://kube",
    telegram_url="http://phone",
    telegram_token="not-a-real-token",
    telegram_chat_id="42",
    llm_api_key="",
)
ALERT = {
    "status": "firing",
    "labels": {"alertname": "TuraqApiDownDev", "deployment_environment": "dev", "severity": "page"},
    "annotations": {"summary": "Turaq API (dev) is down"},
    "startsAt": "2026-12-12T10:00:00Z",
}


class Fake:
    def __init__(self, llm_reply: dict[str, Any] | None = None, fail: str = "") -> None:
        self.requests: list[urllib.request.Request] = []
        self.llm_reply = llm_reply or {}
        self.fail = fail

    def __call__(self, req: urllib.request.Request, timeout: float) -> Any:
        self.requests.append(req)
        url = req.full_url
        if self.fail and self.fail in url:
            raise OSError("boom")
        if url.startswith("http://prom"):
            return {"data": {"result": [{"value": [0, "1.5"]}]}}
        if url.startswith("http://loki"):
            line = [["1", "unhandled error"]]
            stream = {"exc_type": "OperationalError", "trace_id": "abc123"}
            return {"data": {"result": [{"stream": stream, "values": line}]}}
        if url.startswith("http://tempo"):
            names = ["GET /api/v1/listings", "GET /api/v1/listings", "SELECT turaq"]
            return {
                "traces": [{"traceID": f"t{i}", "rootTraceName": n} for i, n in enumerate(names)]
            }
        if url.startswith("https://kube"):
            if url.endswith("/deployments"):
                note = {
                    "turaq.kz/change": "1a2b3c4 break listings\n app/routers/listings.py | 2 +-"
                }
                spec = {"replicas": 0, "template": {"metadata": {"annotations": note}}}
                return {"items": [{"metadata": {"name": "api"}, "spec": spec}]}
            return {"items": []}
        if url.startswith("http://phone"):
            return {"ok": True}
        return self.llm_reply

    def posts(self) -> list[str]:
        return [r.full_url for r in self.requests if r.get_method() == "POST"]


class WebhookTest(unittest.TestCase):
    def test_firing_alert_sends_one_phone_message_with_cause_and_runbook(self) -> None:
        fake = Fake()
        [packet] = responder.handle_webhook({"alerts": [ALERT]}, CONFIG, fake)
        [post] = [r for r in fake.requests if r.get_method() == "POST"]
        message = json.loads(post.data or b"{}")["text"]
        self.assertIn("scaled to 0 replicas", message)
        self.assertIn("kubectl -n turaq-dev get deploy,pods", message)
        self.assertIn("not executed", message)
        self.assertIn("abc123", packet)
        self.assertIn("not run: no API key configured", packet)

    def test_phone_and_packet_name_the_endpoint_and_the_deployed_commit(self) -> None:
        fake = Fake()
        [packet] = responder.handle_webhook({"alerts": [ALERT]}, CONFIG, fake)
        [post] = [r for r in fake.requests if r.get_method() == "POST"]
        message = json.loads(post.data or b"{}")["text"]
        self.assertIn("Endpoint: GET /api/v1/listings", message)
        self.assertIn("Deployed: 1a2b3c4 break listings", message)
        self.assertIn("app/routers/listings.py | 2 +-", packet)

    def test_database_errors_point_to_the_database_runbook_not_a_rollback(self) -> None:
        fake = Fake()
        labels = {"alertname": "TuraqApiHigh5xxRatio", "deployment_environment": "dev"}
        [packet] = responder.handle_webhook({"alerts": [{**ALERT, "labels": labels}]}, CONFIG, fake)
        self.assertIn("section 2. Database unavailable", packet)
        self.assertNotIn("rollout undo", packet)

    def test_environment_label_cannot_inject_into_queries(self) -> None:
        fake = Fake()
        labels = {"alertname": "X", "deployment_environment": 'dev"} or up{a="'}
        responder.handle_webhook({"alerts": [{**ALERT, "labels": labels}]}, CONFIG, fake)
        self.assertFalse(
            [r for r in fake.requests if "or+up" in r.full_url or "or%20up" in r.full_url]
        )

    def test_resolved_alert_sends_nothing(self) -> None:
        fake = Fake()
        resolved = ALERT | {"status": "resolved"}
        self.assertEqual(responder.handle_webhook({"alerts": [resolved]}, CONFIG, fake), [])
        self.assertEqual(fake.requests, [])

    def test_unreachable_source_still_pages(self) -> None:
        fake = Fake(fail="loki")
        [packet] = responder.handle_webhook({"alerts": [ALERT]}, CONFIG, fake)
        self.assertIn("unavailable (OSError: boom)", packet)
        self.assertIn("phone message sent: True", packet)


class ReadOnlyTest(unittest.TestCase):
    def test_only_post_is_the_phone_message(self) -> None:
        fake = Fake()
        responder.handle_webhook({"alerts": [ALERT]}, CONFIG, fake)
        self.assertEqual(fake.posts(), ["http://phone/botnot-a-real-token/sendMessage"])
        self.assertTrue(all(r.get_method() in ("GET", "POST") for r in fake.requests))

    def test_kubernetes_paths_outside_the_allow_list_are_refused(self) -> None:
        evidence = responder.Evidence(CONFIG, Fake())
        for path in (
            "/api/v1/namespaces/turaq-dev/secrets",
            "/api/v1/namespaces/kube-system/pods",
            "/api/v1/namespaces/turaq-dev/pods/api-1/exec",
        ):
            with self.assertRaises(PermissionError):
                evidence.kube(path)

    def test_source_has_no_way_to_run_commands(self) -> None:
        source = Path(responder.__file__).read_text(encoding="utf-8")
        for forbidden in ("import subprocess", "os.system", "os.popen", "eval(", "exec("):
            self.assertNotIn(forbidden, source)

    def test_cluster_role_grants_only_get_and_list(self) -> None:
        manifest = (ROOT / "infra/k8s/observability/oncall.yaml").read_text(encoding="utf-8")
        verbs = re.findall(r"verbs: \[(.*?)\]", manifest)
        self.assertTrue(verbs)
        for line in verbs:
            self.assertLessEqual({v.strip(' "') for v in line.split(",")}, {"get", "list"})
        self.assertNotIn('"secrets"', manifest)


class ModelTest(unittest.TestCase):
    def config(self) -> responder.Config:
        return responder.Config(**(CONFIG.__dict__ | {"llm_api_key": "test-value"}))

    def test_model_gets_no_tools_and_its_text_is_quoted(self) -> None:
        fake = Fake({"stop_reason": "end_turn", "content": [{"type": "text", "text": "Scaled."}]})
        self.assertEqual(responder.model_assessment("packet", self.config(), fake), "Scaled.")
        body = json.loads(fake.requests[0].data or b"{}")
        self.assertNotIn("tools", body)
        self.assertEqual(body["model"], "claude-opus-5-5")

    def test_refusal_and_errors_do_not_raise(self) -> None:
        refused = Fake({"stop_reason": "refusal", "content": []})
        self.assertIn("declined", responder.model_assessment("p", self.config(), refused))
        broken = Fake(fail="anthropic")
        self.assertIn("OSError", responder.model_assessment("p", self.config(), broken))


if __name__ == "__main__":
    unittest.main()
