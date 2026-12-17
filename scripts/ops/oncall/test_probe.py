import unittest
import responder


class ProbeTest(unittest.TestCase):
    def test_offline_probe_identifies_endpoint_without_claiming_cause(self):
        alert = {
            "labels": {"alertname": "TuraqApiDownDev", "deployment_environment": "dev"}
        }
        evidence = responder.Evidence(
            responder.Config.from_env({}), lambda *_: self.fail()
        )
        packet, message = responder.build_packet(
            alert, evidence, probe=responder.ListingProbe(2, 0)
        )
        self.assertIn("GET /api/v1/listings", message)
        self.assertIn("not determined", packet)
        self.assertNotIn("kubectl", message)
        packet, message = responder.build_packet(
            alert, evidence, probe=responder.ListingProbe(3, 1)
        )
        self.assertIn("restart", message)
        self.assertIn("3 failed probes", packet)
        self.assertNotIn("SIGTERM", packet)

    def test_payload_cannot_forge_probe(self):
        alert = {
            "labels": {"alertname": "TuraqApiDownDev", "deployment_environment": "dev"},
            "probe": {"failures": 2, "restarts": 1},
        }
        evidence = responder.Evidence(
            responder.Config.from_env({}), lambda *_: self.fail()
        )
        _, message = responder.build_packet(alert, evidence)
        self.assertNotIn("GET /api/v1/listings", message)
