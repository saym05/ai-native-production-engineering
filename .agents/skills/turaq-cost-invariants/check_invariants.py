"""Turaq monthly-cost and booking invariant checker (read-only).

Usage (from the repository root):
    python .agents/skills/turaq-cost-invariants/check_invariants.py [--skip-tests] [--self-test]

Exit code 0 when every invariant holds, 1 otherwise. Standard library only; the pytest step
shells out to `uv run pytest` inside backend/.
"""

from __future__ import annotations

import argparse
import ast
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

DERIVED = {"monthly_total_kzt", "monthly_total_complete"}
ALLOWED_WRITER = "apply_cost"
WRITE_CALLS = {"Listing", "values", "update", "insert"}  # constructors / SQL builders
INPUT_SCHEMAS = {"ListingIn", "ListingPatch"}
PYTEST_ARGS = [
    "tests/test_costs.py",
    "tests/test_api.py",
    "-k",
    "test_costs or cost or total or price or booking or cancel",
]


@dataclass
class Finding:
    file: str
    line: int
    func: str
    what: str


class WriteFinder(ast.NodeVisitor):
    """Finds writes to derived cost columns and reports the enclosing function."""

    def __init__(self, file: str) -> None:
        self.file = file
        self.stack: list[str] = []
        self.findings: list[Finding] = []

    def _func(self) -> str:
        return self.stack[-1] if self.stack else "<module>"

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.stack.append(node.name)
        self.generic_visit(node)
        self.stack.pop()

    visit_AsyncFunctionDef = visit_FunctionDef  # type: ignore[assignment]

    def _targets(self, target: ast.expr) -> list[ast.Attribute]:
        if isinstance(target, ast.Attribute):
            return [target]
        if isinstance(target, (ast.Tuple, ast.List)):
            return [a for t in target.elts for a in self._targets(t)]
        return []

    def _flag(self, node: ast.AST, what: str) -> None:
        if self._func() != ALLOWED_WRITER:
            self.findings.append(Finding(self.file, node.lineno, self._func(), what))  # type: ignore[attr-defined]

    def visit_Assign(self, node: ast.Assign) -> None:
        for target in node.targets:
            for attr in self._targets(target):
                if attr.attr in DERIVED:
                    self._flag(node, f"assignment to .{attr.attr}")
        self.generic_visit(node)

    def visit_AugAssign(self, node: ast.AugAssign) -> None:
        for attr in self._targets(node.target):
            if attr.attr in DERIVED:
                self._flag(node, f"augmented assignment to .{attr.attr}")
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        name = (
            node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
        )
        if name == "setattr" and len(node.args) >= 2:
            key = node.args[1]
            if isinstance(key, ast.Constant) and key.value in DERIVED:
                self._flag(node, f"setattr(..., {key.value!r})")
        if name in WRITE_CALLS:
            for kw in node.keywords:
                if kw.arg in DERIVED:
                    self._flag(node, f"{name}({kw.arg}=...)")
        self.generic_visit(node)


def scan_writes(app_dir: Path) -> list[Finding]:
    findings: list[Finding] = []
    for path in sorted(app_dir.rglob("*.py")):
        finder = WriteFinder(str(path.relative_to(app_dir.parent.parent)).replace("\\", "/"))
        finder.visit(ast.parse(path.read_text(encoding="utf-8"), filename=str(path)))
        findings += finder.findings
    return findings


def input_schema_leaks(schemas: Path) -> list[str]:
    """Mass-assignment guard: PATCH applies body fields with setattr, so input schemas must
    never accept the derived columns."""
    tree = ast.parse(schemas.read_text(encoding="utf-8"))
    leaks = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name in INPUT_SCHEMAS:
            for item in node.body:
                if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
                    if item.target.id in DERIVED:
                        leaks.append(f"{node.name}.{item.target.id}")
    return leaks


def booking_index_present(backend: Path) -> list[str]:
    problems = []
    models = (backend / "app" / "models.py").read_text(encoding="utf-8")
    if "uq_booking_one_confirmed_per_slot" not in models or "status = 'confirmed'" not in models:
        problems.append("models.py: partial unique index on confirmed bookings missing")
    migrations = "".join(
        p.read_text(encoding="utf-8") for p in (backend / "migrations" / "versions").glob("*.py")
    )
    if "uq_booking_one_confirmed_per_slot" not in migrations:
        problems.append("migrations: no migration creates uq_booking_one_confirmed_per_slot")
    return problems


def run_tests(backend: Path) -> tuple[bool, str]:
    proc = subprocess.run(
        ["uv", "run", "pytest", "-q", *PYTEST_ARGS],
        cwd=backend,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    lines = [ln for ln in (proc.stdout + proc.stderr).splitlines() if ln.strip()]
    tail = next(
        (ln for ln in reversed(lines) if "passed" in ln or "failed" in ln),
        lines[-1] if lines else "no output",
    )
    return proc.returncode == 0, tail.strip("= ")


def self_test() -> int:
    """Prove the AST rules catch what they claim to catch, and allow apply_cost."""
    bad = (
        "def apply_cost(l):\n    l.monthly_total_kzt, l.monthly_total_complete = 1, True\n"
        "def patch(l):\n    l.monthly_total_kzt = 5\n"
        "def bulk(db):\n    db.execute(update(Listing).values(monthly_total_kzt=0))\n"
        "def sneaky(l):\n    setattr(l, 'monthly_total_complete', True)\n"
        "def fine(c):\n    return CostBreakdown(monthly_total_kzt=c.total_kzt)\n"
    )
    finder = WriteFinder("<self-test>")
    finder.visit(ast.parse(bad))
    got = sorted((f.func, f.what) for f in finder.findings)
    want = sorted(
        [
            ("patch", "assignment to .monthly_total_kzt"),
            ("bulk", "values(monthly_total_kzt=...)"),
            ("sneaky", "setattr(..., 'monthly_total_complete')"),
        ]
    )
    print("self-test:", "PASS" if got == want else f"FAIL got={got}")
    return 0 if got == want else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", type=Path, default=Path.cwd())
    ap.add_argument("--skip-tests", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    backend = args.repo / "backend"
    ok = True
    print("# turaq-cost-invariants report\n")

    writes = scan_writes(backend / "app")
    print(f"## 1. Derived cost columns written only in `{ALLOWED_WRITER}()`")
    if writes:
        ok = False
        for f in writes:
            print(f"- FAIL {f.file}:{f.line} in `{f.func}`: {f.what}")
    else:
        print("- PASS: no writes to monthly_total_kzt / monthly_total_complete outside apply_cost")

    leaks = input_schema_leaks(backend / "app" / "schemas.py")
    print("\n## 2. Input schemas cannot set derived columns (mass assignment)")
    print(f"- FAIL: {', '.join(leaks)}" if leaks else "- PASS: ListingIn, ListingPatch clean")
    ok = ok and not leaks

    booking = booking_index_present(backend)
    print("\n## 3. One confirmed booking per slot (partial unique index in model and migration)")
    print("\n".join(f"- FAIL {p}" for p in booking) if booking else "- PASS: model and migration")
    ok = ok and not booking

    print("\n## 4. Invariant tests")
    if args.skip_tests:
        print("- SKIPPED (--skip-tests)")
    else:
        passed, tail = run_tests(backend)
        print(f"- {'PASS' if passed else 'FAIL'}: pytest -q {' '.join(PYTEST_ARGS)} -> {tail}")
        ok = ok and passed

    print(f"\nRESULT: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
