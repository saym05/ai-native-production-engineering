import pytest

from app.costs import monthly_cost


def test_utilities_included_total_is_rent() -> None:
    c = monthly_cost(250_000, True, None, 250_000, 0)
    assert (c.total_kzt, c.complete, c.move_in_kzt) == (250_000, True, 500_000)


def test_unknown_excluded_utilities_marks_incomplete() -> None:
    c = monthly_cost(200_000, False, None, 0, 0)
    assert (c.total_kzt, c.complete) == (200_000, False)


def test_known_utilities_added_and_commission_rounded() -> None:
    c = monthly_cost(180_000, False, 35_000, 180_000, 50)
    assert c.total_kzt == 215_000
    assert c.move_in_kzt == 215_000 + 180_000 + 90_000


def test_commission_half_up_rounding() -> None:
    assert monthly_cost(101, True, None, 0, 50).move_in_kzt == 101 + 51


@pytest.mark.parametrize("rent", [0, -1])
def test_rejects_non_positive_rent(rent: int) -> None:
    with pytest.raises(ValueError):
        monthly_cost(rent, True, None, 0, 0)
