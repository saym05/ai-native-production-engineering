from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from orchestrator.cli import main
from orchestrator.config import REPO_ROOT
from orchestrator.graph import mermaid


def test_orchestrator_md_mermaid_matches_code_exactly() -> None:
    doc = (REPO_ROOT / "docs" / "agents" / "ORCHESTRATOR.md").read_text(encoding="utf-8")
    blocks = re.findall(r"```mermaid\n(.*?)```", doc, flags=re.S)
    assert blocks, "ORCHESTRATOR.md has no mermaid block"
    assert blocks[0] == mermaid(), "regenerate with: python -m orchestrator mermaid"


def test_cli_fake_run_end_to_end(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code = main(
        ["run", "--title", "Demo", "--body", "b", "--driver", "fake", "--runs-dir", str(tmp_path)]
    )
    assert code == 0
    out = json.loads(capsys.readouterr().out)
    assert out["status"] == "awaiting_human_approval"
    assert out["pr"].endswith("/pull/950")
    run_file = Path(out["run_file"])
    assert run_file.parent == tmp_path and run_file.exists()

    main(
        ["approve", out["run_id"], "--by", "owner", "--driver", "fake", "--runs-dir", str(tmp_path)]
    )
    approved = json.loads(capsys.readouterr().out)
    assert approved["status"] == "approved_for_prod"


def test_cli_mermaid(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["mermaid"]) == 0
    assert capsys.readouterr().out.startswith("flowchart LR")
