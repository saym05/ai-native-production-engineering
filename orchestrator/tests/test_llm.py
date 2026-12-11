from __future__ import annotations

import json
from pathlib import Path

from orchestrator.llm import ClaudeCliDriver, extract_json_object, parse_claude_json

FIXTURES = Path(__file__).parent / "fixtures"


def test_real_auth_error_payload_is_a_failure_despite_subtype_success() -> None:
    # Captured from `claude -p --output-format json` on this machine (2026-12-11).
    raw = (FIXTURES / "claude_auth_error.json").read_text(encoding="utf-8")
    assert json.loads(raw)["subtype"] == "success"
    res = parse_claude_json(raw)
    assert res.ok is False
    assert "Failed to authenticate" in res.error
    assert res.total_cost_usd == 0
    assert res.raw_meta["terminal_reason"] == "api_error"


def test_success_payload_extracts_cost_usage_turns_duration() -> None:
    # Shape of a successful result message; numbers are illustrative.
    payload = {
        "type": "result",
        "subtype": "success",
        "is_error": False,
        "result": '{"decision": "approve"}',
        "total_cost_usd": 0.0421,
        "num_turns": 3,
        "duration_ms": 8123,
        "usage": {
            "input_tokens": 12,
            "output_tokens": 345,
            "cache_read_input_tokens": 9000,
            "cache_creation_input_tokens": 1200,
        },
    }
    res = parse_claude_json(json.dumps(payload))
    assert res.ok
    assert res.total_cost_usd == 0.0421
    assert res.usage == {
        "input_tokens": 12,
        "output_tokens": 345,
        "cache_read_input_tokens": 9000,
        "cache_creation_input_tokens": 1200,
    }
    assert (res.num_turns, res.duration_ms) == (3, 8123)


def test_non_json_output_is_a_failure() -> None:
    assert parse_claude_json("Error: something").ok is False


def test_argv_has_budget_turns_and_node_tools() -> None:
    argv = ClaudeCliDriver().argv("dev", 40, 1.2)
    joined = " ".join(argv)
    assert "-p --output-format json --max-turns 40 --max-budget-usd 1.20" in joined
    assert "--permission-mode acceptEdits" in joined
    intake = ClaudeCliDriver().argv("intake", 3, 0.15)
    assert "Edit" not in intake and "--permission-mode" not in intake


def test_extract_json_object_from_prose_and_fences() -> None:
    assert extract_json_object('Sure.\n```json\n{"decision": "reject"}\n```') == {
        "decision": "reject"
    }
    assert extract_json_object('verdict {"decision": "approve", "q": []} done') == {
        "decision": "approve",
        "q": [],
    }
    assert extract_json_object("no json here") is None
