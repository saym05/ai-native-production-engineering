"""Demand-based (dynamic) rent suggestion. Pure and deterministic: no model, no I/O.

The price insight says what comparable flats ask. This moves that figure with what is happening
now, using only data Turaq records itself:

- demand: viewing requests for this listing in the last DEMAND_WINDOW against the average of its
  comparables in the same window;
- time on market: a listing still unrented after a month or two is priced above what renters take.

The percentages are a stated policy, not a fitted model: there is no rental outcome data to fit
them to. The result is advice to the lister; it never changes a listing price.
"""

from dataclasses import dataclass
from datetime import timedelta
from typing import Literal

DEMAND_WINDOW = timedelta(days=14)
HIGH_DEMAND_RATIO = 1.5
MAX_ADJUSTMENT_PCT = 10
ROUND_TO_KZT = 1000

Factor = Literal["high_demand", "no_demand", "on_market_30_days", "on_market_60_days"]


@dataclass(frozen=True)
class Adjustment:
    factor: Factor
    percent: int


@dataclass(frozen=True)
class DynamicRent:
    base_rent_kzt: int
    suggested_rent_kzt: int
    total_percent: int
    requests: int
    comparable_average_requests: float
    days_on_market: int
    adjustments: tuple[Adjustment, ...]


def dynamic_rent(
    base_rent_kzt: int,
    requests: int,
    comparable_requests: list[int],
    days_on_market: int,
) -> DynamicRent:
    """`comparable_requests` holds one request count per comparable listing, zeros included."""
    average = sum(comparable_requests) / len(comparable_requests) if comparable_requests else 0.0
    adjustments: list[Adjustment] = []
    # With nobody asking about any comparable flat there is no demand signal at all.
    if average > 0:
        if requests > HIGH_DEMAND_RATIO * average:
            adjustments.append(Adjustment("high_demand", 5))
        elif requests == 0:
            adjustments.append(Adjustment("no_demand", -5))
    if days_on_market > 60:
        adjustments.append(Adjustment("on_market_60_days", -6))
    elif days_on_market > 30:
        adjustments.append(Adjustment("on_market_30_days", -3))
    total = sum(a.percent for a in adjustments)
    total = max(-MAX_ADJUSTMENT_PCT, min(MAX_ADJUSTMENT_PCT, total))
    exact = base_rent_kzt * (100 + total)
    step = 100 * ROUND_TO_KZT
    suggested = (exact + step // 2) // step * ROUND_TO_KZT
    return DynamicRent(
        base_rent_kzt=base_rent_kzt,
        suggested_rent_kzt=suggested,
        total_percent=total,
        requests=requests,
        comparable_average_requests=round(average, 2),
        days_on_market=days_on_market,
        adjustments=tuple(adjustments),
    )
