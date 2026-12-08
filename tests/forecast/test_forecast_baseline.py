from datetime import date
from decimal import Decimal

import pytest

from fdg.forecast.forecast import backtest, forecast_history, forecast_series
from fdg.forecast.models import History

D = Decimal


def history(revenues, start_year=2024):
    rows = []
    for i, r in enumerate(revenues):
        y, m = start_year + i // 12, i % 12 + 1
        rows.append(
            {
                "month": date(y, m, 1),
                "revenue": D(str(r)),
                "variable_costs": D(str(r)) * D("0.4"),
                "fixed_costs": D("30000"),
            }
        )
    return History(rows=rows)


def test_backtest_error_of_naive_on_a_rising_series():
    # hide 130, 140, 150; naive predicts 120 each time -> errors 10, 20, 30 -> average 20
    assert backtest([D(x) for x in (100, 110, 120, 130, 140, 150)], "naive_last") == D("20")


def test_trend_wins_on_a_straight_line():
    f = forecast_series("revenue", [D(100 + 10 * i) for i in range(8)], 2)
    assert f.method == "linear_trend"
    assert f.backtest_mae == D("0.00")
    assert f.values == [D("180.00"), D("190.00")]


def test_seasonal_wins_when_every_year_repeats():
    year = [100, 90, 95, 120, 200, 180, 100, 90, 110, 130, 150, 250]
    f = forecast_series("revenue", [D(x) for x in year * 2], 3)
    assert f.method == "seasonal_naive"
    assert f.values == [D("100.00"), D("90.00"), D("95.00")]


def test_short_history_uses_average_and_warns():
    b = forecast_history(history([100, 200, 300]), horizon=2)
    assert b.revenue == [D("200.00"), D("200.00")]
    assert b.details[0].method == "moving_average"
    assert any("not compared" in w for w in b.warnings)


def test_baseline_months_follow_the_history():
    b = forecast_history(history([100] * 11), horizon=3)  # Jan to Nov 2024
    assert b.months == [date(2024, 12, 1), date(2025, 1, 1), date(2025, 2, 1)]
    assert any("seasonality" in w for w in b.warnings)


def test_horizon_limits():
    with pytest.raises(ValueError, match="horizon"):
        forecast_history(history([100] * 6), horizon=25)
