"""Baseline forecast: for each series, test every method on the last months it has not seen,
and keep the one with the smallest error (backtesting)."""

from __future__ import annotations

from decimal import Decimal

from fdg.forecast.methods import METHODS, MIN_HISTORY, moving_average
from fdg.forecast.models import MAX_HORIZON, Baseline, History, SeriesForecast, money, next_month

ZERO = Decimal("0")
HOLDOUT = 3  # months hidden from each method and used to measure its error
MIN_FOR_BACKTEST = HOLDOUT + 3  # below this, there is too little data to compare methods
SERIES = ["revenue", "variable_costs", "fixed_costs"]


def mean_abs_error(predicted: list[Decimal], actual: list[Decimal]) -> Decimal:
    return sum((abs(p - a) for p, a in zip(predicted, actual, strict=True)), ZERO) / len(actual)


def backtest(history: list[Decimal], method: str) -> Decimal:
    """Hide the last HOLDOUT months, forecast them from the rest, return the average error."""
    train, test = history[:-HOLDOUT], history[-HOLDOUT:]
    return mean_abs_error(METHODS[method](train, HOLDOUT), test)


def forecast_series(name: str, history: list[Decimal], horizon: int) -> SeriesForecast:
    if len(history) < MIN_FOR_BACKTEST:
        values = moving_average(history, horizon)
        return SeriesForecast(
            name=name,
            method="moving_average",
            backtest_mae=None,
            naive_mae=None,
            values=[money(v) for v in values],
        )
    train_len = len(history) - HOLDOUT
    errors = {m: backtest(history, m) for m in METHODS if train_len >= MIN_HISTORY[m]}
    best = min(errors, key=lambda m: errors[m])  # ties keep the earlier, simpler method
    values = METHODS[best](history, horizon)
    return SeriesForecast(
        name=name,
        method=best,
        backtest_mae=money(errors[best]),
        naive_mae=money(errors["naive_last"]),
        values=[money(v) for v in values],
    )


def forecast_history(history: History, horizon: int = 12) -> Baseline:
    if not 1 <= horizon <= MAX_HORIZON:
        raise ValueError(f"horizon must be between 1 and {MAX_HORIZON} months")
    months, m = [], history.last_month
    for _ in range(horizon):
        m = next_month(m)
        months.append(m)
    details = [forecast_series(s, history.series(s), horizon) for s in SERIES]

    n = len(history.rows)
    warnings = []
    if n < MIN_FOR_BACKTEST:
        warnings.append(
            f"Only {n} months of history: methods were not compared, a 3-month average is used."
        )
    elif n - HOLDOUT < MIN_HISTORY["seasonal_naive"]:
        warnings.append(
            "Less than 15 months of history: yearly seasonality (Ramadan, Eid, school season) "
            "was not checked."
        )
    return Baseline(
        months=months,
        revenue=details[0].values,
        variable_costs=details[1].values,
        fixed_costs=details[2].values,
        details=details,
        warnings=warnings,
    )
