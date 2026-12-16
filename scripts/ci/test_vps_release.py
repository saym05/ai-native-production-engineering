"""Offline release checks run by the existing traceability workflow on every PR."""

import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import call, patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/release"))
import receive  # noqa: E402

BUNDLE = dict(
    revision="e" * 40,
    api="sha256:" + "0" * 64,
    web="sha256:" + "1" * 64,
    pgbouncer="sha256:" + "2" * 64,
)


class Release(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.state = Path(temp.name)
        self.last = self.state / "last-good.yaml"
        self.args = SimpleNamespace(env="dev", domain="example.kz")
        for name in ["kube", "render", "smoke"]:
            p = patch.object(receive, name)
            setattr(self, name, p.start())
            self.addCleanup(p.stop)
        self.render.side_effect = [b"candidate", b"migration"]

    def deploy(self):
        receive.deploy(self.args, BUNDLE, self.state)

    def test_release_format(self):
        receive.check_release(BUNDLE)
        for bad in (
            {"revision": "main"},
            {"web": "latest"},
            {"api": "sha256:123"},
            {"extra": "args"},
        ):
            with self.assertRaises(ValueError):
                receive.check_release(BUNDLE | bad)

    def test_identity_bound_to_main_workflow_and_environment(self):
        claims = dict(
            repository_id="1489824382",
            repository=receive.REPO,
            ref="refs/heads/main",
            event_name="workflow_dispatch",
            workflow_ref=receive.REPO
            + "/.github/workflows/release.yml@refs/heads/main",
            environment="turaq-dev",
            sha=BUNDLE["revision"],
        )
        receive.check_claims(claims, "dev", BUNDLE["revision"])
        for field in claims:
            with self.assertRaises(ValueError):
                receive.check_claims(
                    claims | {field: "different"}, "dev", BUNDLE["revision"]
                )
        with self.assertRaises(ValueError):
            receive.check_claims(claims, "prod", BUNDLE["revision"])

    def test_success(self):
        self.deploy()
        self.assertEqual(self.last.read_bytes(), b"candidate")
        self.kube.assert_any_call("dev", "create", "-f", "-", data=b"migration")
        self.assertEqual(
            sum(c.args[1] == "rollout" for c in self.kube.call_args_list), 4
        )
        self.smoke.assert_called_once_with("dev", "example.kz")

    def test_migration_failure_never_changes_workloads(self):
        self.kube.side_effect = [None, None, None, RuntimeError()]
        with self.assertRaises(RuntimeError):
            self.deploy()
        self.assertEqual(len(self.kube.call_args_list), 4)
        self.smoke.assert_not_called()
        self.assertFalse(self.last.exists())

    def test_failed_first_install(self):
        self.smoke.side_effect = RuntimeError()
        with self.assertRaises(RuntimeError):
            self.deploy()
        self.assertFalse(self.last.exists())
        self.assertEqual(self.smoke.call_count, 1)

    def test_bad_smoke_restores_only_workloads_and_stays_failed(self):
        self.last.write_bytes(b"old")
        self.smoke.side_effect = [ValueError(), None]
        with self.assertRaises(ValueError):
            self.deploy()
        self.assertEqual(self.last.read_bytes(), b"old")
        self.assertEqual(self.smoke.call_count, 2)
        self.assertEqual(
            sum(c.args[1] == "create" for c in self.kube.call_args_list), 1
        )
        self.assertIn(
            call("dev", "apply", "-f", "-", data=b"old"), self.kube.call_args_list
        )

    def test_readiness_failure_and_failed_recovery(self):
        self.last.write_bytes(b"old")
        self.kube.side_effect = [None] * 5 + [TimeoutError(), RuntimeError()]
        with self.assertRaises(RuntimeError):
            self.deploy()
        self.kube.assert_called_with("dev", "apply", "-f", "-", data=b"old")
        self.assertEqual(self.last.read_bytes(), b"old")

    def test_manual_dispatch_and_protection(self):
        flow = (ROOT / ".github/workflows/release.yml").read_text()
        self.assertIn("workflow_dispatch:", flow)
        for event in ("pull_request:", "push:", "schedule:"):
            self.assertNotIn(event, flow)
        for guard in (
            "TURAQ_RELEASE_ENABLED",
            "TURAQ_PROD_ENABLED",
            "needs: [images, dev]",
            "/approvals",
            "environment: turaq-prod",
        ):
            self.assertIn(guard, flow)
        self.assertEqual(flow.count("packages: write"), 1)


class Smoke(unittest.TestCase):
    @patch("receive.subprocess.check_output")
    def test_production_checks_both_hosts(self, run):
        result = json.dumps({"items": []}).encode()
        run.side_effect = [b"<html>", result, result, b'{"status":"ok"}']
        receive.smoke("prod", "example.kz")
        self.assertEqual(run.call_args.args[0][-1], "https://api.example.kz/readyz")

    @patch("receive.subprocess.check_output")
    def test_reject_spa_for_api(self, run):
        run.return_value = b"<html>"
        with self.assertRaises(ValueError):
            receive.smoke("dev", "example.kz")
