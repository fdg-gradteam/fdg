"""Inputs and outputs of the forecast and what-if feature. All money is Decimal (EGP)."""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from pydantic import BaseModel, Field, field_validator, model_validator

CENT = Decimal("0.01")
MIN_MONTHS = 3  # fewer months than this is not a history, it is a guess
MAX_HORIZON = 24  # months; further than two years ahead is not decision support


def money(x: Decimal) -> Decimal:
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def next_month(d: date) -> date:
    return date(d.year + d.month // 12, d.month % 12 + 1, 1)


class MonthRow(BaseModel):
    month: date = Field(description="First day of the month, e.g. 2026-01-01")
    revenue: Decimal = Field(ge=0, description="Net sales for the month, without VAT (EGP)")
    variable_costs: Decimal = Field(ge=0, description="Costs that move with sales volume (EGP)")
    fixed_costs: Decimal = Field(ge=0, description="Rent, salaries and other fixed costs (EGP)")

    @field_validator("month")
    @classmethod
    def first_of_month(cls, v: date) -> date:
        if v.day != 1:
            raise ValueError("month must be the first day of the month")
        return v

    @property
    def profit(self) -> Decimal:
        return self.revenue - self.variable_costs - self.fixed_costs


class History(BaseModel):
    rows: list[MonthRow] = Field(min_length=MIN_MONTHS)

    @model_validator(mode="after")
    def consecutive_months(self) -> History:
        for before, after in zip(self.rows, self.rows[1:], strict=False):
            if after.month != next_month(before.month):
                raise ValueError(
                    f"months must be consecutive with no gaps or repeats: "
                    f"{before.month:%Y-%m} is followed by {after.month:%Y-%m}"
                )
        return self

    def series(self, name: str) -> list[Decimal]:
        return [getattr(r, name) for r in self.rows]

    @property
    def last_month(self) -> date:
        return self.rows[-1].month


class Scenario(BaseModel):
    """A what-if change applied to every forecast month. Percent values: 10 means +10%."""

    name: str = Field(default="Scenario", min_length=1)
    price_change_pct: Decimal = Field(default=Decimal("0"), ge=-100, le=500)
    volume_change_pct: Decimal = Field(default=Decimal("0"), ge=-100, le=500)
    variable_cost_change_pct: Decimal = Field(default=Decimal("0"), ge=-100, le=500)
    fixed_cost_change: Decimal = Field(
        default=Decimal("0"), description="Added to fixed costs every month, e.g. a new hire (EGP)"
    )


class SeriesForecast(BaseModel):
    name: str
    method: str
    backtest_mae: Decimal | None = Field(
        description="Average error on the last months; None = not tested"
    )
    naive_mae: Decimal | None
    values: list[Decimal]


class Baseline(BaseModel):
    """The forecast if nothing changes."""

    months: list[date]
    revenue: list[Decimal]
    variable_costs: list[Decimal]
    fixed_costs: list[Decimal]
    details: list[SeriesForecast] = []
    warnings: list[str] = []

    @model_validator(mode="after")
    def same_length(self) -> Baseline:
        n = len(self.months)
        if not (len(self.revenue) == len(self.variable_costs) == len(self.fixed_costs) == n):
            raise ValueError("every series must have one value per month")
        return self


class ScenarioMonth(BaseModel):
    month: date
    revenue: Decimal
    variable_costs: Decimal
    fixed_costs: Decimal
    profit: Decimal
    cash: Decimal


class ScenarioResult(BaseModel):
    scenario: Scenario
    months: list[ScenarioMonth]
    total_revenue: Decimal
    total_profit: Decimal
    ending_cash: Decimal
    first_negative_cash_month: date | None
    profit_change_vs_baseline: Decimal
    warnings: list[str]
    disclaimer: str = (
        "FDG offers decision support. A forecast is an estimate from past months, "
        "not a promise; check big decisions with your accountant."
    )
