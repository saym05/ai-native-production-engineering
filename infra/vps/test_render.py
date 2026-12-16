"""Offline coverage. kubectl kustomize reads files only."""

import unittest
from argparse import Namespace
from unittest.mock import patch
import yaml
from render import app, monitoring, release_images, ROOT
from initialize import create

RELEASE = {
    "revision": "c" * 40,
    **{key: "sha256:" + "b" * 64 for key in ("web", "api", "pgbouncer")},
}


def config(env, profile):
    return Namespace(
        domain="example.kz",
        env=env,
        profile=profile,
        issuer="acme-production",
        registry="ghcr.io/group",
        private=True,
        external=False,
        storage="local-path",
    )


class Profiles(unittest.TestCase):
    def test_apps(self):
        for profile in ("reduced", "recommended"):
            for env in ("dev", "prod"):
                with self.subTest(profile=profile, env=env):
                    docs = [d for _, d in app(config(env, profile), RELEASE)]
                    indexed = {
                        (d["kind"], d["metadata"]["name"]): d["spec"]
                        for d in docs
                        if "spec" in d
                    }
                    data = yaml.safe_dump_all(docs)
                    self.assertEqual(len(list(yaml.safe_load_all(data))), len(docs))
                    for forbidden in (
                        "turaq.local",
                        ":local",
                        "host=postgres-backend",
                        "kind: Secret\n",
                        "kind: StatefulSet",
                    ):
                        self.assertNotIn(forbidden, data)
                    self.assertIn("host=db-rw", data)
                    self.assertIn("@pgbouncer:6432", data)
                    self.assertTrue(
                        all(d["metadata"]["namespace"] == "turaq-" + env for d in docs)
                    )
                    self.assertEqual(indexed["Cluster", "db"]["instances"], 1)
                    self.assertIn(("NetworkPolicy", "private-pool"), indexed)
                    self.assertEqual(
                        indexed["Certificate", "turaq"]["issuerRef"]["name"],
                        "acme-production",
                    )
                    self.assertEqual(
                        indexed["Middleware", "api-auth-rate"]["rateLimit"]["average"],
                        2,
                    )
                    self.assertIn(
                        "Content-Security-Policy",
                        indexed["Middleware", "headers"]["headers"][
                            "customResponseHeaders"
                        ],
                    )
                    backup = indexed["CronJob", "postgres-backup"]["jobTemplate"][
                        "spec"
                    ]["template"]["spec"]
                    self.assertIn(
                        "encrypted:turaq/" + env, backup["containers"][0]["args"]
                    )
                    self.assertEqual(
                        backup["initContainers"][0]["env"][0]["value"], "db-rw"
                    )
                    self.assertIn(("HorizontalPodAutoscaler", "api"), indexed)
                    self.assertIn(("PodDisruptionBudget", "web"), indexed)
                    for name in ("api", "web", "worker", "pgbouncer"):
                        pod = indexed["Deployment", name]["template"]["spec"]
                        self.assertEqual(
                            pod["imagePullSecrets"], [{"name": "ghcr-pull"}]
                        )
                        container = pod["containers"][0]
                        self.assertRegex(
                            container["image"],
                            r"^ghcr.io/group/turaq-.+:sha-c{40}@sha256:b{64}$",
                        )
                        for key in (
                            "livenessProbe",
                            "readinessProbe",
                            "startupProbe",
                            "resources",
                        ):
                            self.assertIn(key, container)
                    job = indexed["Job", "api-migrate-" + "c" * 12]["template"]["spec"]
                    self.assertEqual(
                        job["containers"][0]["env"][0]["valueFrom"]["secretKeyRef"][
                            "key"
                        ],
                        "database-url",
                    )

    def test_observability(self):
        for profile in ("reduced", "recommended"):
            docs = list(monitoring(config("obs", profile)))
            self.assertFalse(
                any(
                    d["metadata"]["name"] in ("mock-telegram", "oncall-phone-mock")
                    for d in docs
                )
            )
            self.assertEqual(sum(d["kind"] == "PersistentVolumeClaim" for d in docs), 2)
            self.assertIn("oncall-telegram", yaml.safe_dump_all(docs))
        chart = yaml.safe_load((ROOT / "vps/traefik.yaml").read_text())
        self.assertIn(
            "additionalArguments", yaml.safe_load(chart["spec"]["valuesContent"])
        )

    def test_unsafe_release(self):
        for registry, change in (
            ("docker.io/me", {}),
            ("ghcr.io/me", {"api": "latest"}),
            ("ghcr.io/me", {"revision": "main"}),
        ):
            with self.assertRaises(ValueError):
                release_images(registry, RELEASE | change)

    @patch("initialize.subprocess.run")
    @patch("initialize.subprocess.check_output", return_value=b"secret/db-owner")
    def test_refuse_existing_credentials(self, check, run):
        with self.assertRaises(SystemExit):
            create("dev")
        run.assert_not_called()
