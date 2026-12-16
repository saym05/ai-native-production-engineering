"""Run offline with python3 -m unittest discover -s scripts/ci."""

import unittest
from unittest.mock import Mock, patch

from pr_traceability import PolicyError, metadata, validate


def issue(number, *labels):
    return {"number": number, "labels": [{"name": label} for label in labels]}


class TraceabilityTests(unittest.TestCase):
    def test_accepts_area_or_type_with_other_labels(self):
        for label in ("bug", "backend", "ci-cd", "documentation", "phone-triggered"):
            with self.subTest(label=label):
                lookup = Mock(return_value=issue(17, "help wanted", label))
                validate("Summary\n\nCloses #17\r\nRefs #42", lookup)
                lookup.assert_called_once_with(17)

    def test_rejects_non_closing_or_hidden_references_without_requests(self):
        for body in (
            None,
            "",
            "Refs #17",
            "Fixes #17",
            "closes #17",
            "Closes #0",
            "Closes #number",
            "Closes other/repo#17",
            "Closes #17a",
            "Closes #17, #19",
            "Closes #17 $(echo bad)",
            "> Closes #17",
            "    Closes #17",
            "<!--\nCloses #17\n-->",
            "```md\nCloses #17\n```",
            "~~~\nCloses #17\n~~~",
        ):
            with self.subTest(body=body):
                lookup = Mock()
                with self.assertRaises(PolicyError):
                    validate(body, lookup)
                lookup.assert_not_called()

    def test_rejects_invalid_issue_targets(self):
        for item in (
            None,
            {},
            issue(18, "bug"),
            {**issue(17, "bug"), "pull_request": {}},
            issue(17),
            issue(17, "question", "good first issue"),
            issue(17, "duplicate", "bug"),
            issue(17, "wontfix"),
            issue(17, "invalid"),
        ):
            with self.subTest(item=item), self.assertRaises(PolicyError):
                validate("Closes #17", Mock(return_value=item))

    def test_checks_every_distinct_closing_target(self):
        lookup = Mock(side_effect=[issue(17, "backend"), issue(18)])
        with self.assertRaisesRegex(PolicyError, "#18"):
            validate("Closes #17\nCloses #17\nCloses #18", lookup)
        self.assertEqual(lookup.call_count, 2)

    def test_template_needs_a_real_issue(self):
        from pathlib import Path

        template = (
            Path(__file__).resolve().parents[2] / ".github/pull_request_template.md"
        )
        with self.assertRaises(PolicyError):
            validate(template.read_text(encoding="utf-8"), Mock())

    @patch.dict("os.environ", {"GITHUB_REPOSITORY": "team/project"})
    @patch("pr_traceability.subprocess.run")
    def test_unavailable_or_malformed_api_response_fails_closed(self, run):
        run.side_effect = [OSError("private diagnostic"), Mock(stdout="not JSON")]
        for _ in range(2):
            with self.assertRaisesRegex(PolicyError, "Cannot verify issues/17") as exc:
                metadata("issues/17")
            self.assertNotIn("private diagnostic", str(exc.exception))
        self.assertEqual(
            run.call_args.args[0], ["gh", "api", "repos/team/project/issues/17"]
        )
