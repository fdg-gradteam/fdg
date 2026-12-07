from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from fdg.forecast.models import History, MonthRow, Scenario, money, next_month


def row(month, revenue="1000", var="400", fixed="300"):
    return {"month": month, "revenue": revenue, "variable_costs": var, "fixed_costs": fixed}


def test_profit_is_revenue_minus_costs():
    assert MonthRow(**row("2026-01-01")).profit == Decimal("300")


def test_month_must_be_first_day():
    with pytest.raises(ValidationError, match="first day"):
        MonthRow(**row("2026-01-15"))


def test_negative_revenue_is_refused():
    with pytest.raises(ValidationError):
        MonthRow(**row("2026-01-01", revenue="-5"))


def test_history_needs_three_consecutive_months():
    History(rows=[row("2025-11-01"), row("2025-12-01"), row("2026-01-01")])
    with pytest.raises(ValidationError, match="consecutive"):
        History(rows=[row("2025-11-01"), row("2026-01-01"), row("2026-02-01")])
    with pytest.raises(ValidationError):
        History(rows=[row("2026-01-01"), row("2026-02-01")])


def test_next_month_rolls_over_the_year():
    assert next_month(date(2026, 12, 1)) == date(2027, 1, 1)


def test_money_rounds_half_up_to_the_piastre():
    assert money(Decimal("10.005")) == Decimal("10.01")


def test_scenario_percent_limits():
    assert Scenario(price_change_pct="10").price_change_pct == Decimal("10")
    with pytest.raises(ValidationError):
        Scenario(volume_change_pct="-150")
