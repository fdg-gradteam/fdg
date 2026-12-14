from decimal import Decimal

import pytest

from fdg.forecast.methods import (
    linear_trend,
    moving_average,
    naive_last,
    seasonal_growth,
    seasonal_naive,
)

D = Decimal


def values(*xs):
    return [D(str(x)) for x in xs]


def test_naive_last_repeats_the_last_month():
    assert naive_last(values(10, 20, 30), 2) == values(30, 30)


def test_moving_average_uses_the_last_three_months():
    assert moving_average(values(100, 10, 20, 30), 2) == values(20, 20)


def test_linear_trend_continues_a_straight_line():
    assert linear_trend(values(100, 110, 120, 130), 3) == values(140, 150, 160)


def test_linear_trend_never_goes_below_zero():
    assert linear_trend(values(30, 20, 10), 3) == values(0, 0, 0)


def test_seasonal_naive_copies_last_year():
    last_year = list(range(1, 13))
    history = values(*([0] * 12 + last_year))
    assert seasonal_naive(history, 14) == values(*last_year, 1, 2)


def test_seasonal_naive_needs_a_full_year():
    with pytest.raises(ValueError, match="12 months"):
        seasonal_naive(values(1, 2, 3), 1)


def test_seasonal_growth_scales_last_year_by_recent_growth():
    year = [100 + 10 * i for i in range(12)]  # 100, 110, ..., 210
    history = values(*year, 110, 121, 132)  # the next 3 months are 10% above last year
    assert seasonal_growth(history, 2) == values("143.0", "154.0")
