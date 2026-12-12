"""Code manually collected app reviews into themes. Offline: makes no network requests.

Input (kept local, gitignored): UTF-8 CSV with the columns
    app, country, date (YYYY-MM-DD), rating, text
and optionally `code`, the theme a person assigned after reading the review.
Do not add reviewer names or other personal data; unknown columns are ignored.

Output: a coding table without review text, plus counts on stdout.

    python scripts/pain_mining/code_reviews.py scripts/pain_mining/data/reviews.csv \
        --collected 2026-12-12 --out scripts/pain_mining/coding_table.csv

The keyword rules have not been evaluated on real reviews. Their error rate is
unknown until a person fills the `code` column and the script reports it.
"""

import argparse
import csv
import hashlib
import re
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

# Codes come from docs/product/validation/pain-mining.md. Order sets the primary code.
RULES: dict[str, str] = {
    "FAKE_LISTING": r"фейк|несуществующ|уже (сдан|снят|прода)|обман\w* объявлен|fake listing",
    "AGENT_POSING": r"риелтор|риэлтор|агент(?!ств\w* недвижимости$)|посредник|маклер|realtor",
    "COST_HIDDEN": r"комисси|скрыт\w* (плат|сбор)|залог|депозит|коммунал|цена не соответ|hidden fee",
    "CONTACT_FAIL": r"не отвеча|не берут трубку|не дозвон|не перезвон|no response|no reply",
    "PAID_PROMO": r"платн|продвижени|деньги за (объявлен|размещен|подач)|pay to post",
    "LIMITS_MODERATION": r"модерац|заблокиров|забанил|отклонил|удалил\w* объявлен|лимит|banned",
    "SEARCH_FILTER": r"фильтр|поиск|на карте|сортиров|filter|search",
    "NOTIFY": r"уведомлен|оповещен|notification|спам",
    "TECHNICAL": r"вылета|зависа|не работает|не открыва|не загруж|глючи|тормози|ошибк|crash|bug",
}
LONG_TERM = r"аренд|снять|сниму|сдать|сдаю|квартир|съ[её]м|\brent|lease"
WINDOW = timedelta(days=730)


def keyword_codes(text: str) -> list[str]:
    lowered = text.lower()
    return [code for code, pattern in RULES.items() if re.search(pattern, lowered)] or ["OTHER"]


def review_key(app: str, text: str, row_number: int) -> str:
    """Same app and same text is one review; very short texts are never merged."""
    normalized = " ".join(text.lower().split())
    unique = normalized if len(normalized) >= 30 else f"{normalized}|{row_number}"
    return hashlib.sha256(f"{app}|{unique}".encode()).hexdigest()[:16]


def code_rows(rows: list[dict[str, str]], collected: date) -> list[dict[str, str]]:
    seen: set[str] = set()
    coded = []
    for number, row in enumerate(rows, start=1):
        rating = int(row["rating"])
        written = date.fromisoformat(row["date"])
        if not (1 <= rating <= 3 and collected - WINDOW <= written <= collected):
            continue
        key = review_key(row["app"], row["text"], number)
        if key in seen:
            continue
        seen.add(key)
        codes = keyword_codes(row["text"])
        manual = (row.get("code") or "").strip().upper()
        coded.append(
            {
                "id_hash": key,
                "app": row["app"],
                "country": row["country"],
                "rating": str(rating),
                "date": row["date"],
                "keyword_code": codes[0],
                "manual_code": manual,
                "primary_code": manual or codes[0],
                "secondary_codes": " ".join(c for c in codes if c != (manual or codes[0])),
                "mentions_rent": "yes" if re.search(LONG_TERM, row["text"].lower()) else "no",
            }
        )
    return coded


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("input", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--collected", type=date.fromisoformat, required=True)
    args = parser.parse_args()

    with args.input.open(encoding="utf-8-sig", newline="") as handle:
        coded = code_rows(list(csv.DictReader(handle)), args.collected)
    if not coded:
        raise SystemExit("No review passed the inclusion rules.")

    with args.out.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(coded[0]))
        writer.writeheader()
        writer.writerows(coded)

    print(f"coded: {len(coded)}")
    print(f"mentioning rent or a flat: {sum(r['mentions_rent'] == 'yes' for r in coded)}")
    for app, count in sorted(Counter(r["app"] for r in coded).items()):
        print(f"app {app}: {count}")
    for code, count in Counter(r["primary_code"] for r in coded).most_common():
        print(f"{code}: {count} ({count / len(coded):.0%})")
    checked = [r for r in coded if r["manual_code"]]
    if checked:
        wrong = sum(r["manual_code"] != r["keyword_code"] for r in checked)
        print(f"keyword rules differ from manual reading: {wrong}/{len(checked)}")
    else:
        print("no manual codes: keyword counts are unverified")


if __name__ == "__main__":
    main()
