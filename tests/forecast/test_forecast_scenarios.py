from datetime import date
from decimal import Decimal

from fdg.forecast.models import Baseline, Scenario
from fdg.forecast.scenarios import run_scenario

D = Decimal


def baseline(months=3):
    return Baseline(
        months=[date(2027, m, 1) for m in range(1, months + 1)],
        revenue=[D("100000")] * months,
        variable_costs=[D("40000")] * months,
        fixed_costs=[D("30000")] * months,
    )


def test_no_change_keeps_the_baseline():
    r = run_scenario(baseline(), Scenario(), opening_cash=D("50000"))
    assert [m.profit for m in r.months] == [D("30000")] * 3
    assert r.ending_cash == D("140000")
    assert r.profit_change_vs_baseline == D("0")
    assert r.first_negative_cash_month is None


def test_price_up_ten_percent_moves_revenue_only():
    r = run_scenario(baseline(1), Scenario(price_change_pct=D("10")), D("0"))
    m = r.months[0]
    assert m.revenue == D("110000.00")
    assert m.variable_costs == D("40000.00")
    assert m.profit == D("40000.00")
    assert r.profit_change_vs_baseline == D("10000.00")


def test_volume_down_twenty_percent_moves_revenue_and_variable_costs():
    r = run_scenario(baseline(1), Scenario(volume_change_pct=D("-20")), D("0"))
    m = r.months[0]
    assert (m.revenue, m.variable_costs, m.profit) == (D("80000.00"), D("32000.00"), D("18000.00"))


def test_new_hire_and_running_out_of_cash():
    # +45,000 fixed per month: profit = 100,000 - 40,000 - 75,000 = -15,000 per month
    r = run_scenario(baseline(), Scenario(fixed_cost_change=D("45000")), opening_cash=D("20000"))
    assert [m.cash for m in r.months] == [D("5000.00"), D("-10000.00"), D("-25000.00")]
    assert r.first_negative_cash_month == date(2027, 2, 1)
    assert any("below zero in 2027-02" in w for w in r.warnings)


def test_combined_scenario_by_hand():
    # revenue 100,000 x 1.05 x 0.90 = 94,500; variable 40,000 x 0.90 x 1.10 = 39,600
    # fixed 30,000 + 5,000 = 35,000; profit = 94,500 - 39,600 - 35,000 = 19,900
    s = Scenario(
        price_change_pct=D("5"),
        volume_change_pct=D("-10"),
        variable_cost_change_pct=D("10"),
        fixed_cost_change=D("5000"),
    )
    r = run_scenario(baseline(1), s, D("0"))
    assert r.months[0].profit == D("19900.00")
    assert r.disclaimer
