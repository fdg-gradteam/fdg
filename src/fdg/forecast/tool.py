"""Forecast and what-if as a tool the advisor agent can call. Plain types in, JSON-safe dict out."""

from __future__ import annotations

from decimal import Decimal

from fdg.forecast.forecast import forecast_history
from fdg.forecast.io import HistoryFileError, load_history_csv
from fdg.forecast.models import Scenario
from fdg.forecast.scenarios import run_scenario


def forecast_what_if_tool(
    history_csv: str,
    horizon_months: int = 12,
    opening_cash: str = "0",
    price_change_pct: str = "0",
    volume_change_pct: str = "0",
    variable_cost_change_pct: str = "0",
    fixed_cost_change: str = "0",
) -> dict:
    """Forecast the next months from monthly history and test a what-if scenario.

    Use when the user asks what happens to profit or cash if prices, sales volume, supplier
    costs or fixed costs change, or when cash would run out. Every number in the result comes
    from this tool; quote them as they are.

    Args:
        history_csv: CSV text with header month,revenue,variable_costs,fixed_costs.
        horizon_months: months to forecast, 1 to 24.
        opening_cash: cash available now, in EGP.
        price_change_pct: e.g. "10" for prices +10%.
        volume_change_pct: e.g. "-20" for 20% fewer units sold.
        variable_cost_change_pct: e.g. "5" if suppliers raise prices 5%.
        fixed_cost_change: EGP added to fixed costs every month, e.g. a new salary.
    """
    try:
        history = load_history_csv(history_csv)
        baseline = forecast_history(history, horizon=horizon_months)
    except (HistoryFileError, ValueError) as e:
        return {"error": str(e)}
    scenario = Scenario(
        name="what-if",
        price_change_pct=Decimal(price_change_pct),
        volume_change_pct=Decimal(volume_change_pct),
        variable_cost_change_pct=Decimal(variable_cost_change_pct),
        fixed_cost_change=Decimal(fixed_cost_change),
    )
    result = run_scenario(baseline, scenario, Decimal(opening_cash))
    out = result.model_dump(mode="json")
    out["methods"] = {d.name: d.method for d in baseline.details}
    return out
