"""Honest monthly cost. Pure functions, no I/O. See docs/specs/PRD.md, feature F1."""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal


@dataclass(frozen=True)
class MonthlyCost:
    total_kzt: int
    complete: bool  # False when utilities are excluded and unknown
    move_in_kzt: int  # first month total + deposit + agent commission


def monthly_cost(
    rent_kzt: int,
    utilities_included: bool,
    utilities_kzt: int | None,
    deposit_kzt: int,
    commission_pct: Decimal | float,
) -> MonthlyCost:
    if rent_kzt <= 0:
        raise ValueError("rent must be positive")
    if utilities_included:
        total, complete = rent_kzt, True
    elif utilities_kzt is None:
        total, complete = rent_kzt, False
    else:
        total, complete = rent_kzt + utilities_kzt, True
    commission = (Decimal(rent_kzt) * Decimal(str(commission_pct)) / 100).quantize(
        Decimal(1), rounding=ROUND_HALF_UP
    )
    return MonthlyCost(total, complete, total + deposit_kzt + int(commission))
