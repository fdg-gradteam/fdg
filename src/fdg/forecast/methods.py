"""Five simple, explainable forecast methods. Each takes past monthly values (oldest first)
and returns `horizon` future values. All math is Decimal; nothing goes below zero.

Why simple methods: with 12 to 36 months of data, simple methods are hard to beat, and every
number can be explained to a shop owner and checked by hand.
"""

from __future__ import annotations

from collections.abc import Callable
from decimal import Decimal

ZERO = Decimal("0")
MA_WINDOW = 3  # months averaged by moving_average
SEASON = 12  # months in a year, for seasonal_naive

Method = Callable[[list[Decimal], int], list[Decimal]]


def not_negative(values: list[Decimal]) -> list[Decimal]:
    return [max(v, ZERO) for v in values]


def naive_last(history: list[Decimal], horizon: int) -> list[Decimal]:
    """Every future month = the last month."""
    return [history[-1]] * horizon


def moving_average(history: list[Decimal], horizon: int) -> list[Decimal]:
    """Every future month = the average of the last MA_WINDOW months."""
    window = history[-MA_WINDOW:]
    return [sum(window, ZERO) / len(window)] * horizon


def linear_trend(history: list[Decimal], horizon: int) -> list[Decimal]:
    """A straight line through all past months (least squares), continued forward."""
    n = len(history)
    xs = [Decimal(i) for i in range(n)]
    x_mean = sum(xs, ZERO) / n
    y_mean = sum(history, ZERO) / n
    sxx = sum(((x - x_mean) ** 2 for x in xs), ZERO)
    sxy = sum(((x - x_mean) * (y - y_mean) for x, y in zip(xs, history, strict=True)), ZERO)
    slope = sxy / sxx if sxx else ZERO
    intercept = y_mean - slope * x_mean
    return not_negative([intercept + slope * Decimal(n + k) for k in range(horizon)])


def seasonal_naive(history: list[Decimal], horizon: int) -> list[Decimal]:
    """Every future month = the same month one year earlier. Needs 12 months or more."""
    if len(history) < SEASON:
        raise ValueError("seasonal_naive needs at least 12 months")
    last_year = history[-SEASON:]
    return [last_year[k % SEASON] for k in range(horizon)]


def seasonal_growth(history: list[Decimal], horizon: int) -> list[Decimal]:
    """Same month last year, scaled by recent growth.

    growth = (last 3 months) / (the same 3 months one year earlier). Needs 15 months or more.
    Fixes seasonal_naive's blind spot: a business that grows 10% a year.
    """
    if len(history) < SEASON + MA_WINDOW:
        raise ValueError("seasonal_growth needs at least 15 months")
    recent = sum(history[-MA_WINDOW:], ZERO)
    year_before = sum(history[-SEASON - MA_WINDOW : -SEASON], ZERO)
    growth = recent / year_before if year_before else Decimal("1")
    return not_negative([v * growth for v in seasonal_naive(history, horizon)])


# Order matters: when two methods are equally good, the simpler (earlier) one wins.
METHODS: dict[str, Method] = {
    "naive_last": naive_last,
    "moving_average": moving_average,
    "linear_trend": linear_trend,
    "seasonal_naive": seasonal_naive,
    "seasonal_growth": seasonal_growth,
}

MIN_HISTORY = {
    "naive_last": 1,
    "moving_average": 1,
    "linear_trend": 2,
    "seasonal_naive": SEASON,
    "seasonal_growth": SEASON + MA_WINDOW,
}
