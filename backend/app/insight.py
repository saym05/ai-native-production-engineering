"""Price insight from comparable listings. Pure and deterministic: no model, no I/O.

The router passes the monthly totals of comparable listings (active, same city and number of
rooms, utilities known, the listing itself excluded).

- Sample: the district's comparables when there are at least MIN_SAMPLE, otherwise the city's.
- Median and quartiles use linear interpolation, rounded half up to whole tenge.
- Percentile: share of the sample that is cheaper, counting equal totals as half.
- Suggested rent: the middle half of the totals minus this listing's own utilities.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from statistics import quantiles
from typing import Literal

MIN_SAMPLE = 5


@dataclass(frozen=True)
class Insight:
    status: Literal["ok", "not_enough_data"]
    scope: Literal["district", "city"] | None
    sample_size: int
    median_total_kzt: int | None = None
    percentile: int | None = None
    suggested_rent_min_kzt: int | None = None
    suggested_rent_max_kzt: int | None = None


def _round(value: float) -> int:
    return math.floor(value + 0.5)


def price_insight(
    total_kzt: int,
    total_complete: bool,
    utilities_in_total_kzt: int | None,
    district_totals: Sequence[int],
    city_totals: Sequence[int],
) -> Insight:
    """`utilities_in_total_kzt` is what the listing adds to the rent (0 when included)."""
    scope: Literal["district", "city"] = "district"
    totals = district_totals
    if len(totals) < MIN_SAMPLE:
        scope, totals = "city", city_totals
    if len(totals) < MIN_SAMPLE:
        return Insight("not_enough_data", None, len(totals))

    low, median, high = (_round(q) for q in quantiles(totals, n=4, method="inclusive"))
    percentile = rent_min = rent_max = None
    # Without the utilities amount this listing's total is too low to compare.
    if total_complete and utilities_in_total_kzt is not None:
        cheaper = sum(t < total_kzt for t in totals)
        equal = sum(t == total_kzt for t in totals)
        percentile = _round(100 * (cheaper + equal / 2) / len(totals))
        if low > utilities_in_total_kzt:
            rent_min = low - utilities_in_total_kzt
            rent_max = high - utilities_in_total_kzt
    return Insight("ok", scope, len(totals), median, percentile, rent_min, rent_max)
