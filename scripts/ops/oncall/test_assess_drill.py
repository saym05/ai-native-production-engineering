import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from assess_drill import measurements  # noqa: E402

LOG = """private notes should never reach model
t 0.5 /api/v1/listings ConnectionResetError
t 0.8 /api/v1/listings ConnectionAbortedError
t 1.2 /api/v1/listings 200
t 1.5 /api/v1/listings 200
t 1.8 /api/v1/listings 200
t PASS missed probes 2 first restored response (s) 1.2 three consecutive successes (s) 1.8 restart delta 1
"""


class AssessmentTest(unittest.TestCase):
    def test_numeric_allowlist(self):
        data = measurements(LOG)
        self.assertEqual(
            data,
            dict(
                route="GET /api/v1/listings",
                errors={"ConnectionResetError": 1, "ConnectionAbortedError": 1},
                api_restart_delta=1,
                first_restored_seconds=1.2,
                third_success_seconds=1.8,
            ),
        )

    def test_bad_input(self):
        for bad in (
            LOG + LOG,
            LOG.replace("probes 2", "probes 3"),
            LOG.replace("delta 1", "delta 0"),
            LOG.split("PASS")[0],
        ):
            with self.assertRaises(ValueError):
                measurements(bad)
