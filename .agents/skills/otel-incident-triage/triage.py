"""Read-only incident triage for the Turaq API. Writes a diagnosis packet in markdown.

Usage (from the repository root, standard library only):
    python .agents/skills/otel-incident-triage/triage.py \
        --logs api.log --prometheus http://prometheus:9090 --tempo http://tempo:3200 \
        --since 30m --out packet.md

Every input is optional; an unreachable endpoint becomes an "unreachable" line in the packet,
never a crash. Only HTTP GET and `git log` / `git show --stat` are used: nothing is written
anywhere except --out.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

EXC_LINE = re.compile(r"^([A-Za-z_][\w.]*(?:Error|Exception|Timeout|Refused))(?::\s*(.*))?$")
PROM_QUERIES = {
    "5xx rate by route (stable semconv)": (
        "sum by (http_route) (rate(http_server_request_duration_seconds_count"
        '{{http_response_status_code=~"5.."}}[{w}]))'
    ),
    "5xx rate by route (old semconv)": (
        "sum by (http_target) (rate(http_server_duration_milliseconds_count"
        '{{http_status_code=~"5.."}}[{w}]))'
    ),
    "p95 latency seconds by route": (
        "histogram_quantile(0.95, sum by (le, http_route) "
        "(rate(http_server_request_duration_seconds_bucket[{w}])))"
    ),
    "targets down": "up == 0",
}
HINTS = {
    "OperationalError": "database unreachable or rejecting connections (DSN, credentials, "
    "database missing, pool exhausted)",
    "InvalidCatalogName": "the configured database does not exist",
    "IntegrityError": "constraint violation leaking as 500 (missing 409 mapping?)",
    "ExternalUnavailable": "an external API (Nominatim/Overpass/Telegram) is down; check the "
    "circuit breaker",
    "TimeoutError": "upstream timeout; check DB latency and external API timeouts",
}


@dataclass
class LogFindings:
    lines: int = 0
    json_lines: int = 0
    levels: Counter[str] = field(default_factory=Counter)
    status_by_route: dict[str, Counter[int]] = field(default_factory=lambda: defaultdict(Counter))
    durations: dict[str, list[float]] = field(default_factory=lambda: defaultdict(list))
    exceptions: Counter[str] = field(default_factory=Counter)
    exception_msgs: dict[str, str] = field(default_factory=dict)
    trace_ids: list[str] = field(default_factory=list)
    tracebacks: int = 0


def parse_logs(path: Path) -> LogFindings:
    f = LogFindings()
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        f.lines += 1
        line = raw.strip()
        if line.startswith("{"):
            try:
                entry: dict[str, Any] = json.loads(line)
            except json.JSONDecodeError:
                continue
            f.json_lines += 1
            f.levels[str(entry.get("level", "?"))] += 1
            route = entry.get("route")
            if route is not None and "status" in entry:
                f.status_by_route[str(route)][int(entry["status"])] += 1
                if "duration_ms" in entry:
                    f.durations[str(route)].append(float(entry["duration_ms"]))
            if entry.get("exc_type"):
                f.exceptions[str(entry["exc_type"])] += 1
            if entry.get("trace_id") and entry.get("level") in ("ERROR", "CRITICAL"):
                f.trace_ids.append(str(entry["trace_id"]))
            continue
        if line.startswith("Traceback"):
            f.tracebacks += 1
        m = EXC_LINE.match(line)
        if m:
            name = m.group(1).rsplit(".", 1)[-1]
            f.exceptions[name] += 1
            f.exception_msgs.setdefault(name, (m.group(2) or "")[:200])
        if line.startswith(("ERROR", "CRITICAL")):
            f.levels[line.split(":", 1)[0]] += 1
    return f


def p95(values: list[float]) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(0.95 * len(ordered)))] if ordered else 0.0


def http_get(url: str, timeout: float) -> tuple[bool, Any]:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:  # noqa: S310  read-only GET
            return True, json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, ValueError) as exc:
        return False, f"{type(exc).__name__}: {getattr(exc, 'reason', exc)}"


def prometheus(base: str, window: str, timeout: float) -> list[str]:
    out = []
    for title, template in PROM_QUERIES.items():
        q = template.format(w=window)
        ok, data = http_get(f"{base}/api/v1/query?{urllib.parse.urlencode({'query': q})}", timeout)
        if not ok:
            out.append(f"- {title}: unreachable ({data})")
            return out + [f"- remaining {len(PROM_QUERIES) - 1} queries skipped"]
        series = data.get("data", {}).get("result", [])
        if not series:
            out.append(f"- {title}: no series")
        for s in series[:8]:
            labels = ",".join(f"{k}={v}" for k, v in s["metric"].items() if k != "__name__")
            out.append(f"- {title}: {labels or '(all)'} = {s['value'][1]}")
    return out


def tempo(base: str, since_s: int, timeout: float) -> list[str]:
    end = int(datetime.now(UTC).timestamp())
    params = {
        "q": "{ status = error }",
        "limit": "10",
        "start": str(end - since_s),
        "end": str(end),
    }
    ok, data = http_get(f"{base}/api/search?{urllib.parse.urlencode(params)}", timeout)
    if not ok:
        return [f"- error traces: unreachable ({data})"]
    traces = data.get("traces", [])
    lines = [f"- error traces in window: {len(traces)}"]
    for t in traces[:10]:
        lines.append(
            f"  - {t.get('traceID')} {t.get('rootServiceName')} {t.get('rootTraceName')} "
            f"{t.get('durationMs', '?')} ms"
        )
    return lines


def recent_deploys(repo: Path, since: str) -> list[str]:
    def git(*args: str) -> str:
        res = subprocess.run(
            ["git", *args],
            cwd=repo,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        return res.stdout.strip() if res.returncode == 0 else f"(git failed: {res.stderr.strip()})"

    log = git("log", f"--since={since}", "-n", "10", "--date=iso-strict", "--pretty=%h %ad %s")
    stat = git("show", "--stat", "--oneline", "--no-color", "HEAD")
    return [
        "Commits in window (newest first):",
        "```",
        log or "(none)",
        "```",
        "Last commit diff stat:",
        "```",
        "\n".join(stat.splitlines()[:25]),
        "```",
    ]


def diagnose(f: LogFindings | None) -> tuple[str, str, str]:
    if f is None:
        return ("unknown: no log file supplied", "unknown", "attach --logs for the window")
    if f is None or (
        not f.exceptions
        and not any(c >= 500 for counts in f.status_by_route.values() for c in counts)
    ):
        return (
            "no error signal in the supplied logs",
            "unknown",
            "widen the window or attach metrics and traces",
        )
    top_exc = f.exceptions.most_common(1)[0][0] if f.exceptions else "HTTP 5xx"
    errors_by_route = {
        r: sum(n for code, n in c.items() if code >= 500) for r, c in f.status_by_route.items()
    }
    route = max(errors_by_route, key=lambda r: errors_by_route[r]) if errors_by_route else ""
    hint = next((v for k, v in HINTS.items() if k in f.exceptions), "see exception messages")
    cause = f"{top_exc} x{f.exceptions.get(top_exc, 0)}: {hint}"
    if "OperationalError" in f.exceptions:
        action = (
            "check /readyz and the database (pod status, DSN secret, `pg_isready`); if a "
            "deploy changed DB config, roll back with `kubectl rollout undo deploy/api`"
        )
    else:
        action = "compare with the last deploy below; if it correlates, revert that commit"
    return cause, route or "not visible in logs (request never logged)", action


def build_packet(args: argparse.Namespace) -> str:
    now = datetime.now(UTC).isoformat(timespec="seconds")
    since_s = int(args.since[:-1]) * {"m": 60, "h": 3600}[args.since[-1]]
    findings = parse_logs(args.logs) if args.logs else None
    cause, route, action = diagnose(findings)
    out = [
        f"# Incident diagnosis packet ({now})",
        "",
        "Generated by `otel-incident-triage` (read-only). Verify before acting.",
        "",
        "## Summary",
        f"- Suspected root cause: {cause}",
        f"- Affected endpoint: {route}",
        f"- Recommended action: {action}",
        "",
        "## Logs",
    ]
    if findings is None:
        out.append("- no log file supplied")
    else:
        out.append(
            f"- {findings.lines} lines, {findings.json_lines} JSON, levels "
            f"{dict(findings.levels)}, tracebacks {findings.tracebacks}"
        )
        for name, n in findings.exceptions.most_common(5):
            msg = findings.exception_msgs.get(name, "")
            out.append(f"- exception {name} x{n}" + (f": {msg}" if msg else ""))
        for r, counts in sorted(findings.status_by_route.items()):
            out.append(
                f"- route {r}: status {dict(counts)}, p95 {p95(findings.durations[r]):.1f} ms"
            )
        if findings.trace_ids:
            out.append(f"- trace ids on error lines: {', '.join(findings.trace_ids[:5])}")
    out += ["", "## Metrics (Prometheus)"]
    out += (
        prometheus(args.prometheus, args.since, args.timeout)
        if args.prometheus
        else ["- not supplied"]
    )
    out += ["", "## Traces (Tempo)"]
    out += tempo(args.tempo, since_s, args.timeout) if args.tempo else ["- not supplied"]
    out += ["", "## Recent deploys (git)"] + recent_deploys(args.repo, f"{since_s} seconds ago")
    return "\n".join(out) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--logs", type=Path, help="API log file (JSON lines, mixed text is fine)")
    ap.add_argument("--prometheus", help="Prometheus base URL")
    ap.add_argument("--tempo", help="Tempo base URL")
    ap.add_argument("--since", default="30m", help="window, e.g. 15m or 2h")
    ap.add_argument("--repo", type=Path, default=Path.cwd())
    ap.add_argument("--timeout", type=float, default=5.0)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    packet = build_packet(args)
    if args.out:
        args.out.write_text(packet, encoding="utf-8")
    print(packet, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
