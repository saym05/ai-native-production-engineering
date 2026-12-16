import json
from unittest.mock import patch

import pytest

from orchestrator.tools import CmdResult, GhCli

URL = "https://github.com/user/repo/pull/152"
POST = CmdResult(0, json.dumps({"number": 152, "html_url": URL}))
FOUND = CmdResult(0, json.dumps([{"number": 152, "html_url": URL, "state": "open"}]))
TIMEOUT = CmdResult(1, "connectex: A connection attempt failed")


@pytest.mark.parametrize(
    "replies",
    [
        [TIMEOUT, FOUND],
        [TIMEOUT, CmdResult(0, "[]"), POST],
        [TIMEOUT, CmdResult(0, "[]"), TIMEOUT, FOUND],
    ],
)
def test_pr_rest_recovery(replies: list[CmdResult]) -> None:
    with patch("orchestrator.tools.sh", side_effect=[*replies, CmdResult(0, "[]")]) as run:
        pr = GhCli("user/repo").create_pr("agent/151-test", "Title", "Closes #151", ["feature"])
    assert pr == {"url": URL, "number": 152}
    cmds = [call.args[0] for call in run.call_args_list]
    assert "head=user:agent/151-test" in cmds[1]
    assert sum("repos/user/repo/pulls" in c and "POST" in c for c in cmds) <= 1
    assert "repos/user/repo/issues/152/labels" in cmds[-1]


def test_pr_failed_lookup_never_blindly_posts() -> None:
    with patch("orchestrator.tools.sh", return_value=TIMEOUT) as run:
        with pytest.raises(RuntimeError):
            GhCli("user/repo").create_pr("agent/151-test", "Title", "Body", [])
    assert run.call_count >= 2
    assert not any("POST" in c.args[0] for c in run.call_args_list)


def test_pr_denied_fails_without_retry() -> None:
    with patch("orchestrator.tools.sh", return_value=CmdResult(1, "permission denied")) as run:
        with pytest.raises(RuntimeError):
            GhCli().create_pr("agent/151-test", "Title", "Body", [])
    assert run.call_count == 1
