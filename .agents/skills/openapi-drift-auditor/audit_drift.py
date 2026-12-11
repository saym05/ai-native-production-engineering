"""OpenAPI and frontend-types drift auditor (read-only: never overwrites committed files).

Usage (from the repository root, so PyYAML comes from the backend environment):
    uv run --project backend python .agents/skills/openapi-drift-auditor/audit_drift.py

1. Regenerates the OpenAPI 3.1 contract from the FastAPI app into a temp file.
2. Diffs it against docs/specs/openapi.yaml, textually and per operation/schema property,
   and classifies changes as additive or breaking.
3. Checks every operation has a unique operationId (typed clients need it).
4. If frontend/package.json exists, regenerates TypeScript types from the fresh contract with
   openapi-typescript and diffs against frontend/src/api/schema.d.ts. Otherwise reports
   "frontend absent".
Exit 1 on drift or a contract defect.
"""

from __future__ import annotations

import argparse
import difflib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import yaml

METHODS = {"get", "post", "put", "patch", "delete"}


def run(argv: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        argv, cwd=cwd, capture_output=True, encoding="utf-8", errors="replace", check=False
    )


def operations(spec: dict[str, Any]) -> dict[str, str]:
    ops = {}
    for path, item in (spec.get("paths") or {}).items():
        for method, op in item.items():
            if method in METHODS:
                ops[f"{method.upper()} {path}"] = op.get("operationId", "")
    return ops


def properties(spec: dict[str, Any]) -> set[str]:
    out = set()
    for name, schema in ((spec.get("components") or {}).get("schemas") or {}).items():
        for prop in schema.get("properties") or {}:
            out.add(f"{name}.{prop}")
    return out


def structural(old: dict[str, Any], new: dict[str, Any]) -> list[str]:
    lines = []
    o_ops, n_ops = operations(old), operations(new)
    for op in sorted(n_ops.keys() - o_ops.keys()):
        lines.append(f"- additive: new operation {op} ({n_ops[op]})")
    for op in sorted(o_ops.keys() - n_ops.keys()):
        lines.append(f"- BREAKING: operation removed {op} ({o_ops[op]})")
    o_props, n_props = properties(old), properties(new)
    for p in sorted(n_props - o_props):
        lines.append(f"- additive: new schema property {p}")
    for p in sorted(o_props - n_props):
        lines.append(f"- BREAKING: schema property removed {p}")
    return lines


def operation_id_defects(spec: dict[str, Any]) -> list[str]:
    ops = operations(spec)
    defects = [f"- missing operationId: {k}" for k, v in ops.items() if not v]
    seen: dict[str, str] = {}
    for k, v in ops.items():
        if v and v in seen:
            defects.append(f"- duplicate operationId {v}: {seen[v]} and {k}")
        seen[v] = k
    return defects


def frontend_drift(repo: Path, fresh: Path, types_rel: str) -> tuple[bool, str]:
    frontend = repo / "frontend"
    if not (frontend / "package.json").exists():
        return True, "frontend absent (no frontend/package.json): types check skipped"
    committed = frontend / types_rel
    npx = shutil.which("npx")
    if npx is None:
        return False, "npx not found: cannot regenerate types"
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "schema.d.ts"
        res = run([npx, "--yes", "openapi-typescript", str(fresh), "-o", str(out)], frontend)
        if res.returncode != 0:
            return False, f"openapi-typescript failed: {res.stdout[-500:]}{res.stderr[-500:]}"
        if not committed.exists():
            return False, f"{committed} missing"
        a = committed.read_text(encoding="utf-8").splitlines()
        b = out.read_text(encoding="utf-8").splitlines()
        diff = list(difflib.unified_diff(a, b, "committed", "regenerated", lineterm="", n=1))
        if diff:
            return False, "frontend types drift:\n" + "\n".join(diff[:80])
    return True, f"frontend types match ({types_rel})"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, default=Path.cwd())
    ap.add_argument("--types", default="src/api/schema.d.ts", help="path inside frontend/")
    ap.add_argument("--committed", type=Path, help="contract to compare (default: docs/specs)")
    args = ap.parse_args()
    repo: Path = args.repo.resolve()
    committed = args.committed or repo / "docs" / "specs" / "openapi.yaml"
    ok = True
    print("# openapi-drift-auditor report\n")
    with tempfile.TemporaryDirectory() as tmp:
        fresh = Path(tmp) / "openapi.yaml"
        res = run(
            ["uv", "run", "python", "-m", "scripts.export_openapi", str(fresh)], repo / "backend"
        )
        if res.returncode != 0:
            print(f"FAIL: export failed\n{res.stderr[-1500:]}")
            return 1
        print(f"Regenerated: {res.stdout.strip()}")
        old = yaml.safe_load(committed.read_text(encoding="utf-8"))
        new = yaml.safe_load(fresh.read_text(encoding="utf-8"))
        print(f"Compared to: {committed.name} ({len(old.get('paths', {}))} paths)\n")

        print("## 1. Contract drift (generated vs committed)")
        a = committed.read_text(encoding="utf-8").splitlines()
        b = fresh.read_text(encoding="utf-8").splitlines()
        diff = list(difflib.unified_diff(a, b, "committed", "generated", lineterm="", n=1))
        if diff:
            ok = False
            print(f"- FAIL: {sum(1 for d in diff if d[:1] in '+-')} changed lines")
            print("\n".join(structural(old, new)) or "- (formatting-only differences)")
            print("```diff\n" + "\n".join(diff[:60]) + "\n```")
            print("Fix: cd backend && uv run python -m scripts.export_openapi, then commit.")
        else:
            print("- PASS: no drift")

        print("\n## 2. operationId present and unique")
        defects = operation_id_defects(new)
        print("\n".join(defects) if defects else f"- PASS: {len(operations(new))} operations")
        ok = ok and not defects

        print("\n## 3. Frontend generated types")
        f_ok, msg = frontend_drift(repo, fresh, args.types)
        print(f"- {'PASS' if f_ok else 'FAIL'}: {msg}")
        ok = ok and f_ok

    print(f"\nRESULT: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
