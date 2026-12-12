"""Print the funnel: uv run python -m scripts.funnel_report [--days 30]

Reads the database named by TURAQ_DATABASE_URL. It only reads.
"""

import argparse
import sys
from datetime import UTC, datetime, timedelta

from app.db import get_session
from app.funnel import FunnelReport, report

STEPS = ("first_visit", "visit", "search", "detail", "share", "signup", "booking", "alert")


def share(part: int, whole: int) -> str:
    return f"{part}/{whole} ({part / whole:.0%})" if whole else f"{part}/{whole} (no data)"


def render(data: FunnelReport, days: int) -> str:
    lines = [f"Funnel, last {days} days (tab sessions that reached each step)", ""]
    lines.append("source".ljust(10) + "".join(s.rjust(13) for s in STEPS))
    for source in sorted(data.steps) or ["(none)"]:
        counts = data.steps.get(source, {})
        lines.append(source.ljust(10) + "".join(str(counts.get(s, 0)).rjust(13) for s in STEPS))
    lines += [
        "",
        "Day-7 return (cohorts at least 14 days old): "
        + share(data.returned_d7, data.first_visits_in_mature_cohorts),
        "Renters older than 7 days with an active alert: "
        + share(data.renters_d7_with_alert, data.renters_d7),
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=30, choices=range(1, 366), metavar="1..365")
    args = parser.parse_args()
    today = datetime.now(UTC).date()
    for db in get_session():
        data = report(db, today - timedelta(days=args.days - 1), today)
        sys.stdout.write(render(data, args.days) + "\n")
