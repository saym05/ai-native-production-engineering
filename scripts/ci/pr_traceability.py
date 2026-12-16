"""Check current PR metadata using read-only GitHub API access. No PR text goes to a shell."""

import json
import os
import re
import subprocess
import sys

# Repository work labels. Triage-only labels such as "help wanted" do not classify work.
WORK_LABELS = {
    "accessibility",
    "adr",
    "ai-agent",
    "backend",
    "bug",
    "chore",
    "ci-cd",
    "docs",
    "documentation",
    "e2e-test",
    "enhancement",
    "feature",
    "frontend",
    "infra",
    "integration-test",
    "load-test",
    "observability",
    "phone-triggered",
    "presentation",
    "product",
    "security",
    "skills",
    "spec",
}
DISPOSITIONS = {"duplicate", "invalid", "wontfix"}


class PolicyError(ValueError):
    """Safe, actionable diagnostics. Never include API responses or PR text."""


def closing_issues(body):
    # Exclude HTML comments (including template hints) and Markdown code examples.
    text = re.sub(r"<!--.*?(?:-->|\Z)", "", body or "", flags=re.DOTALL)
    fence = ""
    numbers = set()
    for line in text.splitlines():
        if fence:
            end = line.strip()
            if end.startswith(fence) and not end.strip(fence[0]):
                fence = ""
            continue
        marker = re.match(r" {0,3}(`{3,}|~{3,})", line)
        if marker:
            fence = marker[1]
            continue
        if re.match(r" {0,3}Closes\b", line):
            match = re.fullmatch(r" {0,3}Closes #([1-9][0-9]{0,9})[ \t]*", line)
            if not match:
                raise PolicyError(
                    "Use a separate 'Closes #number' line per local Issue."
                )
            numbers.add(int(match[1]))
    if not numbers:
        raise PolicyError(
            "Add 'Closes #number' on its own line with a local Issue number."
        )
    return sorted(numbers)


def validate(body, lookup):
    numbers = closing_issues(body)
    for number in numbers:
        item = lookup(number)
        if not item or item.get("number") != number or "pull_request" in item:
            raise PolicyError(
                f"#{number} must be an Issue in this repository, not a PR."
            )
        labels = {label["name"].lower() for label in item.get("labels", [])}
        if labels & DISPOSITIONS or not labels & WORK_LABELS:
            raise PolicyError(
                f"#{number} needs a work label and cannot be duplicate, invalid or wontfix. "
                "Check the Issue labels, then rerun this job."
            )
    return numbers


def metadata(path):
    try:
        result = subprocess.run(
            ["gh", "api", f"repos/{os.environ['GITHUB_REPOSITORY']}/{path}"],
            capture_output=True,
            text=True,
            timeout=20,
            check=True,
        )
        return json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        raise PolicyError(
            f"Cannot verify {path}. Check the number and API access, then retry."
        ) from None


def main():
    # A rerun after an Issue label change must inspect current metadata.
    pr = metadata(f"pulls/{int(os.environ['PR_NUMBER'])}")
    numbers = validate(pr["body"], lambda n: metadata(f"issues/{n}"))
    print("Verified labeled Issues", ", ".join(f"#{n}" for n in numbers))


if __name__ == "__main__":
    try:
        main()
    except PolicyError as error:
        sys.exit(f"Traceability check failed. {error}")
