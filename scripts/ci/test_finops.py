import unittest
from decimal import Decimal
from finops import BASE, cost, records, report, trace


class Accounting(unittest.TestCase):
    def test_missing_cost(self):
        self.assertIsNone(cost([{"estimate_usd": 1.1}]))
        self.assertIsNone(cost([{"actual_usd": 1}, {"actual_usd": None}]))
        self.assertEqual(
            cost([{"actual_usd": 0.1}, {"actual_usd": 0.2}]), Decimal("0.3")
        )

    def test_retries_and_cost_grouped_by_issue(self):
        row = records(BASE)[0]
        text = report(
            [
                row | {"actual_usd": 1},
                row | {"actual_usd": 2, "outcome": "escalated", "pr": None},
            ]
        )
        self.assertIn("per feature **3**", text)
        self.assertIn("Shipped features **1**", text)

    def test_trace_omits_request_and_unmeasured_zero(self):
        row = trace(
            dict(
                issue={"number": 1},
                run_id="example",
                driver="codex",
                status="escalated",
                retries=0,
                stages=[],
                totals={"cost_usd": 0},
                request="PRIVATE",
            )
        )
        self.assertNotIn("PRIVATE", report([row]))
        self.assertIsNone(row["actual_usd"])
        self.assertIsNone(row["input"])
