"""Side effects the runner performs itself: GitHub, git worktrees, QA and secret scanning.

Each has a real implementation and a fake one so unit tests never touch GitHub or the repo.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from orchestrator.config import (
    BASE_BRANCH,
    GITHUB_REPO,
    QA_BACKEND_CMD,
    child_env,
    gitleaks_binary,
    qa_env,
)

CO_AUTHOR = "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"


@dataclass
class CmdResult:
    code: int
    out: str

    @property
    def ok(self) -> bool:
        return self.code == 0


def sh(argv: list[str], cwd: Path, timeout: int = 900, shell_cmd: str | None = None) -> CmdResult:
    """Run a command, UTF-8 safe (the repo path contains Cyrillic)."""
    try:
        if shell_cmd is not None:
            bash = shutil.which("bash") or "bash"
            argv = [bash, "-lc", shell_cmd]
        proc = subprocess.run(
            argv,
            cwd=cwd,
            env=child_env() if shell_cmd is None else qa_env(),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return CmdResult(127, f"{type(exc).__name__}: {exc}")
    return CmdResult(proc.returncode, (proc.stdout + proc.stderr).strip())


# ---------------------------------------------------------------- GitHub


class GitHub(Protocol):
    def create_issue(self, title: str, body: str, labels: list[str]) -> dict[str, object]: ...
    def comment(self, number: int, body: str) -> None: ...
    def create_pr(
        self, branch: str, title: str, body: str, labels: list[str]
    ) -> dict[str, object]: ...


class GhCli:
    def __init__(self, repo: str = GITHUB_REPO, cwd: Path | None = None) -> None:
        self.repo = repo
        self.cwd = cwd or Path.cwd()

    def create_issue(self, title: str, body: str, labels: list[str]) -> dict[str, object]:
        argv = ["gh", "issue", "create", "-R", self.repo, "--title", title, "--body", body]
        for label in labels:
            argv += ["--label", label]
        res = sh(argv, self.cwd, timeout=120)
        if not res.ok:
            raise RuntimeError(f"gh issue create failed: {res.out}")
        url = res.out.strip().splitlines()[-1]
        return {"number": int(url.rstrip("/").rsplit("/", 1)[-1]), "url": url}

    def comment(self, number: int, body: str) -> None:
        sh(["gh", "issue", "comment", str(number), "-R", self.repo, "--body", body], self.cwd)

    def create_pr(self, branch: str, title: str, body: str, labels: list[str]) -> dict[str, object]:
        argv = ["gh", "pr", "create", "-R", self.repo, "--base", BASE_BRANCH, "--head", branch]
        argv += ["--title", title, "--body", body]
        for label in labels:
            argv += ["--label", label]
        res = sh(argv, self.cwd, timeout=120)
        if not res.ok:
            transient = (
                "timeout",
                "timed out",
                "connection attempt failed",
                "connection reset",
                "connection refused",
                "unexpected eof",
                "could not resolve host",
                "502 bad gateway",
                "503 service unavailable",
                "504 gateway timeout",
            )
            if res.code != 127 and not any(x in res.out.lower() for x in transient):
                raise RuntimeError("gh pr create failed: check GitHub permissions and branch")
            return self._recover_pr(branch, title, body, labels)
        url = res.out.strip().splitlines()[-1]
        return {"number": int(url.rstrip("/").rsplit("/", 1)[-1]), "url": url}

    def _find_pr(self, branch: str) -> dict[str, object] | None:
        owner = self.repo.split("/")[0]
        args = [
            "gh",
            "api",
            "-X",
            "GET",
            f"repos/{self.repo}/pulls",
            "-f",
            f"head={owner}:{branch}",
            "-f",
            f"base={BASE_BRANCH}",
            "-f",
            "state=all",
        ]
        result = sh(args, self.cwd, timeout=45)
        if not result.ok:
            raise RuntimeError("Cannot confirm GitHub PR status. No blind retry.")
        try:
            rows = json.loads(result.out)
        except ValueError as exc:
            raise RuntimeError("Invalid PR lookup response") from exc
        if rows == []:
            return None
        if (
            not isinstance(rows, list)
            or len(rows) != 1
            or not isinstance(rows[0], dict)
            or rows[0].get("state") != "open"
        ):
            raise RuntimeError("Closed or ambiguous PR for this branch. Check GitHub.")
        return self._pr_result(rows[0])

    def _pr_result(self, data: object) -> dict[str, object]:
        if isinstance(data, dict) and isinstance(data.get("number"), int):
            number = data["number"]
            url = f"https://github.com/{self.repo}/pull/{number}"
            if data.get("html_url") == url:
                return {"number": number, "url": url}
        raise RuntimeError("Unexpected GitHub PR response")

    def _recover_pr(
        self, branch: str, title: str, body: str, labels: list[str]
    ) -> dict[str, object]:
        pr = self._find_pr(branch)
        if pr is None:
            args = [
                "gh",
                "api",
                "-X",
                "POST",
                f"repos/{self.repo}/pulls",
                "-f",
                f"head={branch}",
                "-f",
                f"base={BASE_BRANCH}",
                "-f",
                f"title={title}",
                "-f",
                f"body={body}",
            ]
            result = sh(args, self.cwd, timeout=90)
            try:
                pr = self._pr_result(json.loads(result.out)) if result.ok else None
            except (ValueError, RuntimeError):
                pr = None
            pr = pr or self._find_pr(branch)
            if not pr:
                raise RuntimeError("PR creation not confirmed. Check GitHub.")
        if labels:
            args = ["gh", "api", "-X", "POST", f"repos/{self.repo}/issues/{pr['number']}/labels"]
            for label in labels:
                args += ["-f", f"labels[]={label}"]
            if not sh(args, self.cwd, timeout=45).ok:
                raise RuntimeError(f"PR exists at {pr['url']}, verify labels manually")
        return pr


@dataclass
class FakeGitHub:
    issues: list[dict[str, object]] = field(default_factory=list)
    comments: list[tuple[int, str]] = field(default_factory=list)
    prs: list[dict[str, object]] = field(default_factory=list)
    fail_pr: bool = False

    def create_issue(self, title: str, body: str, labels: list[str]) -> dict[str, object]:
        number = 900 + len(self.issues)
        issue: dict[str, object] = {
            "number": number,
            "url": f"https://github.invalid/{GITHUB_REPO}/issues/{number}",
            "title": title,
            "labels": labels,
        }
        self.issues.append(issue)
        return {"number": number, "url": issue["url"]}

    def comment(self, number: int, body: str) -> None:
        self.comments.append((number, body))

    def create_pr(self, branch: str, title: str, body: str, labels: list[str]) -> dict[str, object]:
        if self.fail_pr:
            raise RuntimeError("gh pr create failed: simulated")
        number = 950 + len(self.prs)
        pr: dict[str, object] = {
            "number": number,
            "url": f"https://github.invalid/{GITHUB_REPO}/pull/{number}",
            "branch": branch,
            "title": title,
            "body": body,
            "labels": labels,
        }
        self.prs.append(pr)
        return {"number": number, "url": pr["url"]}


# ---------------------------------------------------------------- git


class Git(Protocol):
    def create_worktree(self, path: Path, branch: str) -> None: ...
    def commit_all(self, path: Path, message: str) -> bool: ...
    def diff(self, path: Path, *pathspec: str) -> str: ...
    def push(self, path: Path, branch: str) -> None: ...
    def changed(self, path: Path) -> list[str]: ...


class GitCli:
    def __init__(self, repo_root: Path, base: str = BASE_BRANCH) -> None:
        self.repo_root = repo_root
        self.base = base

    def create_worktree(self, path: Path, branch: str) -> None:
        if path.exists():
            return  # resumed run: reuse the isolated worktree
        sh(["git", "fetch", "origin", self.base], self.repo_root, timeout=300)
        path.parent.mkdir(parents=True, exist_ok=True)
        res = sh(
            ["git", "worktree", "add", "-b", branch, str(path), f"origin/{self.base}"],
            self.repo_root,
        )
        if not res.ok:
            raise RuntimeError(f"git worktree add failed: {res.out}")

    def commit_all(self, path: Path, message: str) -> bool:
        nested = [
            p for p in path.rglob(".git") if p.parent != path and "node_modules" not in p.parts
        ]
        if nested:
            raise RuntimeError(f"refusing to commit: nested repository at {nested[0].parent.name}")
        sh(["git", "add", "-A"], path)
        if sh(["git", "diff", "--cached", "--quiet"], path).ok:
            return False  # nothing to commit
        res = sh(["git", "commit", "-m", message], path)
        if not res.ok:
            raise RuntimeError(f"git commit failed: {res.out}")
        return True

    def diff(self, path: Path, *pathspec: str) -> str:
        argv = ["git", "diff", f"origin/{self.base}...HEAD", "--", *pathspec]
        return sh(argv, path).out

    def push(self, path: Path, branch: str) -> None:
        res = sh(["git", "push", "-u", "origin", branch], path, timeout=300)
        if not res.ok:
            raise RuntimeError(f"git push failed: {res.out}")

    def changed(self, path: Path) -> list[str]:
        res = sh(["git", "diff", "--name-only", f"origin/{self.base}...HEAD"], path)
        return [line for line in res.out.splitlines() if line.strip()] if res.ok else []


@dataclass
class FakeGit:
    worktrees: list[tuple[Path, str]] = field(default_factory=list)
    commits: list[str] = field(default_factory=list)
    pushed: list[str] = field(default_factory=list)

    def create_worktree(self, path: Path, branch: str) -> None:
        path.mkdir(parents=True, exist_ok=True)
        self.worktrees.append((path, branch))

    def commit_all(self, path: Path, message: str) -> bool:
        self.commits.append(message)
        return True

    def diff(self, path: Path, *pathspec: str) -> str:
        return "+| F7.1 | Price history lists PriceChange rows oldest first |"

    def push(self, path: Path, branch: str) -> None:
        self.pushed.append(branch)

    def changed(self, path: Path) -> list[str]:
        return ["docs/specs/ACCEPTANCE.md", "backend/app/routers/listings.py"]


# ---------------------------------------------------------------- QA and security


@dataclass
class QAReport:
    passed: bool
    summary: str
    steps: list[dict[str, object]] = field(default_factory=list)


class QARunner(Protocol):
    def run(self, worktree: Path) -> QAReport: ...


def _pytest_summary(output: str) -> str:
    for line in reversed(output.splitlines()):
        if " passed" in line or " failed" in line or " error" in line:
            return line.strip("= ").strip()
    return output.splitlines()[-1] if output else ""


class ShellQA:
    """Backend gate always; frontend gate only when frontend/package.json exists."""

    def run(self, worktree: Path) -> QAReport:
        steps: list[dict[str, object]] = []
        backend = worktree / "backend"
        started = time.monotonic()
        res = sh([], backend, timeout=1200, shell_cmd=QA_BACKEND_CMD)
        steps.append(
            {
                "name": "backend",
                "cmd": f"cd backend && {QA_BACKEND_CMD}",
                "ok": res.ok,
                "seconds": round(time.monotonic() - started, 1),
                "tail": res.out[-3000:],
            }
        )
        frontend = worktree / "frontend"
        if (frontend / "package.json").exists():
            scripts = json.loads((frontend / "package.json").read_text(encoding="utf-8")).get(
                "scripts", {}
            )
            wanted = [s for s in ("lint", "typecheck", "test", "build") if s in scripts]
            cmd = " && ".join(["npm ci"] + [f"npm run -s {s}" for s in wanted])
            started = time.monotonic()
            fres = sh([], frontend, timeout=1200, shell_cmd=cmd)
            steps.append(
                {
                    "name": "frontend",
                    "cmd": f"cd frontend && {cmd}",
                    "ok": fres.ok,
                    "seconds": round(time.monotonic() - started, 1),
                    "tail": fres.out[-3000:],
                }
            )
        else:
            steps.append({"name": "frontend", "ok": True, "skipped": "no frontend/package.json"})
        passed = all(bool(s["ok"]) for s in steps)
        summary = _pytest_summary(str(steps[0]["tail"]))
        return QAReport(passed=passed, summary=summary, steps=steps)


@dataclass
class FakeQA:
    """Returns the scripted verdicts in order, repeating the last one."""

    verdicts: list[bool] = field(default_factory=lambda: [True])
    calls: int = 0

    def run(self, worktree: Path) -> QAReport:
        verdict = self.verdicts[min(self.calls, len(self.verdicts) - 1)]
        self.calls += 1
        summary = "33 passed" if verdict else "1 failed, 32 passed"
        return QAReport(passed=verdict, summary=summary, steps=[{"name": "fake", "ok": verdict}])


class SecurityScanner(Protocol):
    def scan(self, worktree: Path, files: list[str]) -> dict[str, object]: ...


class GitleaksScanner:
    """`gitleaks dir` over every file the agent changed (scanning .venv would be noise), and
    `gitleaks git` over the branch commits, because a push publishes those too."""

    def __init__(self, binary: str | None = None, base: str = BASE_BRANCH) -> None:
        self.binary = binary or gitleaks_binary()
        self.base = base

    def scan(self, worktree: Path, files: list[str]) -> dict[str, object]:
        findings = 0
        scanned = 0
        errors: list[str] = []
        for rel in files:
            target = worktree / rel
            if not target.is_file():
                continue
            scanned += 1
            res = sh([self.binary, "dir", str(target), "--no-banner", "--exit-code", "3"], worktree)
            if res.code == 3:
                findings += 1
            elif res.code != 0:
                errors.append(f"{rel}: {res.out[-200:]}")
        # gitleaks exits 0 with nothing scanned on an unknown range, so check the base first.
        base = f"origin/{self.base}"
        if not sh(["git", "rev-parse", "--verify", "--quiet", base], worktree).ok:
            errors.append(f"history: base {base} not found")
        history = sh(
            [self.binary, "git", f"--log-opts={base}..HEAD", "--no-banner"]
            + ["--redact", "--exit-code", "3", "."],
            worktree,
        )
        if history.code == 3:
            findings += 1
        elif history.code != 0:
            errors.append(f"history: {history.out[-200:]}")
        return {
            "tool": "gitleaks dir + git",
            "files_scanned": scanned,
            "files_with_leaks": findings,
            "errors": errors,
            "ok": findings == 0 and not errors,
        }


@dataclass
class FakeScanner:
    leaks: int = 0

    def scan(self, worktree: Path, files: list[str]) -> dict[str, object]:
        return {
            "tool": "fake",
            "files_scanned": len(files),
            "files_with_leaks": self.leaks,
            "errors": [],
            "ok": self.leaks == 0,
        }
