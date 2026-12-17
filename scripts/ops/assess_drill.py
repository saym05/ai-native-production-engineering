"""Review a saved local drill. Offline unless --codex is explicitly supplied."""

import argparse
import collections
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from oncall.responder import Config, Evidence, ListingProbe, build_packet


def measurements(text):
    rows = re.findall(
        r"^\S+ (\d+(?:\.\d+)?) /api/v1/listings (ConnectionAbortedError|ConnectionResetError|TimeoutError|200)$",
        text,
        re.M,
    )
    matches = re.findall(
        r" PASS missed probes (\d+) first restored response \(s\) ([\d.]+) three consecutive successes \(s\) ([\d.]+) restart delta (\d+)$",
        text,
        re.M,
    )
    if len(matches) != 1 or len(rows) < 5:
        raise ValueError("Expected one completed drill")
    n, first, third, delta = matches[0]
    errors = collections.Counter(status for _, status in rows if status != "200")
    if (
        sum(errors.values()) != int(n)
        or int(delta) < 1
        or int(n) < 2
        or any(v != "200" for _, v in rows[-3:])
        or rows[-3][0] != first
        or rows[-1][0] != third
    ):
        raise ValueError("Inconsistent recovery evidence")
    return dict(
        route="GET /api/v1/listings",
        errors=dict(errors),
        api_restart_delta=int(delta),
        first_restored_seconds=float(first),
        third_success_seconds=float(third),
    )


def assess(data):
    prompt = (
        "Analyze this isolated local Docker incident. No tools. Use only these observations. "
        "In Russian, under 100 words, name the affected route, suspected cause and confidence, "
        "unknowns and next read-only checks for a human. Never assume a deployment or reason for exit. "
        "No commands. " + json.dumps(data)
    )
    env = {
        k: v
        for k, v in os.environ.items()
        if k.upper()
        in {
            "PATH",
            "PATHEXT",
            "USERPROFILE",
            "HOME",
            "LOCALAPPDATA",
            "APPDATA",
            "TEMP",
            "TMP",
            "SYSTEMROOT",
            "WINDIR",
            "COMSPEC",
        }
    }
    with tempfile.TemporaryDirectory() as cwd:

        def invoke(args, stdin=None, timeout=20):
            return subprocess.run(
                ["codex", *args],
                input=stdin,
                capture_output=True,
                encoding="utf8",
                errors="replace",
                timeout=timeout,
                cwd=cwd,
                env=env,
            )

        auth = invoke(["login", "status"])
        if auth.returncode or "chatgpt" not in (auth.stdout + auth.stderr).lower():
            raise RuntimeError("ChatGPT login required")
        result = invoke(
            [
                "exec",
                "--ignore-user-config",
                "--ephemeral",
                "--skip-git-repo-check",
                "--sandbox",
                "read-only",
                "-c",
                'forced_login_method="chatgpt"',
                "-c",
                'model_reasoning_effort="low"',
                "-c",
                "features.shell_tool=false",
                "--json",
                "-",
            ],
            prompt,
            180,
        )
    if result.returncode:
        raise RuntimeError("Codex failed. No automatic retry.")
    events = [json.loads(s) for s in result.stdout.splitlines() if s.strip()]
    answers = [
        e["item"]["text"]
        for e in events
        if e.get("type") == "item.completed" and e["item"]["type"] == "agent_message"
    ]
    if not answers or not any(e.get("type") == "turn.completed" for e in events):
        raise RuntimeError("No completed assessment")
    return answers[-1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("--codex", action="store_true")
    args = parser.parse_args()
    data = measurements(args.log.read_text(encoding="utf-8-sig"))
    print(json.dumps(data), flush=True)
    packet, _ = build_packet(
        {"labels": {"alertname": "TuraqApiDownDev", "deployment_environment": "dev"}},
        Evidence(Config.from_env({}), lambda *_: None),
        probe=ListingProbe(sum(data["errors"].values()), data["api_restart_delta"]),
    )
    print(packet.split("## Metrics")[0])
    if args.codex:
        print("## Codex assessment (advisory only)")
        print(assess(data))


if __name__ == "__main__":
    main()
