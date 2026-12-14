"""Apply a what-if scenario to the baseline forecast and follow the cash month by month.

  revenue        = baseline revenue x (1 + price%) x (1 + volume%)
  variable costs = baseline variable costs x (1 + volume%) x (1 + variable cost%)
  fixed costs    = baseline fixed costs + fixed_cost_change
  profit         = revenue - variable costs - fixed costs
  cash           = previous cash + profit        (starts from opening_cash)

A price change does not move variable costs: selling the same units dearer costs the same.
A volume change moves revenue and variable costs together.
"""

from __future__ import annotations

from decimal import Decimal

from fdg.forecast.models import (
    Baseline,
    Scenario,
    ScenarioMonth,
    ScenarioResult,
    money,
)

ZERO = Decimal("0")
HUNDRED = Decimal("100")


def factor(pct: Decimal) -> Decimal:
    return 1 + pct / HUNDRED


def run_scenario(baseline: Baseline, scenario: Scenario, opening_cash: Decimal) -> ScenarioResult:
    price, volume = factor(scenario.price_change_pct), factor(scenario.volume_change_pct)
    var_cost = factor(scenario.variable_cost_change_pct)

    months: list[ScenarioMonth] = []
    cash = opening_cash
    first_negative = None
    for i, month in enumerate(baseline.months):
        revenue = money(baseline.revenue[i] * price * volume)
        variable = money(baseline.variable_costs[i] * volume * var_cost)
        fixed = money(baseline.fixed_costs[i] + scenario.fixed_cost_change)
        profit = revenue - variable - fixed
        cash = cash + profit
        if cash < 0 and first_negative is None:
            first_negative = month
        months.append(
            ScenarioMonth(
                month=month,
                revenue=revenue,
                variable_costs=variable,
                fixed_costs=fixed,
                profit=profit,
                cash=cash,
            )
        )

    baseline_profit = (
        sum(baseline.revenue, ZERO)
        - sum(baseline.variable_costs, ZERO)
        - sum(baseline.fixed_costs, ZERO)
    )
    total_profit = sum((m.profit for m in months), ZERO)
    warnings = list(baseline.warnings)
    if first_negative is not None:
        warnings.append(
            f"Cash goes below zero in {first_negative:%Y-%m}. "
            "Plan financing or cut costs before then."
        )
    return ScenarioResult(
        scenario=scenario,
        months=months,
        total_revenue=sum((m.revenue for m in months), ZERO),
        total_profit=total_profit,
        ending_cash=cash,
        first_negative_cash_month=first_negative,
        profit_change_vs_baseline=total_profit - baseline_profit,
        warnings=warnings,
    )
