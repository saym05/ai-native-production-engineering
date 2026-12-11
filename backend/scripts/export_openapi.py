"""Write the OpenAPI 3.1 contract generated from the FastAPI app.

CI runs this and fails if docs/specs/openapi.yaml changes (contract drift).
"""

import sys
from pathlib import Path

import yaml

from app.main import app

OUT = Path(__file__).resolve().parents[2] / "docs" / "specs" / "openapi.yaml"

if __name__ == "__main__":
    spec = app.openapi()
    assert spec["openapi"].startswith("3.1"), spec["openapi"]
    text = yaml.safe_dump(spec, sort_keys=False, allow_unicode=True, width=100)
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {target.name} ({len(spec['paths'])} paths, openapi {spec['openapi']})")
