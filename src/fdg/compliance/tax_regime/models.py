"""Inputs and outputs of the Tax Regime Optimizer (F1).

These models only describe and validate data. They hold no tax rate, limit or
threshold: every legal number lives in rules/tax_rules.yaml and is applied by
the calculation modules.
"""

from __future__ import annotations

from decimal import Decimal
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator

from fdg.compliance.tax_rules import RuleUsed

# Same shape as the NUMERIC(14,2) money columns in the database.
Money = Annotated[Decimal, Field(max_digits=14, decimal_places=2)]
Share = Annotated[Decimal, Field(ge=0, le=1)]
Year = Annotated[int, Field(ge=2000, le=2100)]

DISCLAIMER = (
    "FDG offers decision support, not tax advice. "
    "Confirm with your accountant before choosing a regime."
)


class EntityType(StrEnum):
    INDIVIDUAL = "individual"
    COMPANY = "company"


class Regime(StrEnum):
    STANDARD = "standard"
    SIMPLIFIED = "simplified"


class _Input(BaseModel):
    # forbid: a misspelled field (from a form or from the agent) is an error, never ignored.
    model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True)


class _Output(BaseModel):
    # ignore: lets a dumped result (with its computed fields) be loaded back.
    model_config = ConfigDict(frozen=True, extra="ignore")


# ---------------------------------------------------------------- input


class RegimeInput(_Input):
    """One business, one tax year."""

    entity_type: EntityType
    tax_year: Year
    annual_turnover: Money = Field(ge=0, description="Net sales for the year, without VAT (EGP)")
    deductible_costs: Money = Field(
        ge=0, description="Costs deductible under the standard regime (EGP); may exceed turnover"
    )
    activity_code: str = Field(
        pattern=r"^\d{4}$", description="ETA e-invoicing activity code, e.g. 4711"
    )
    activity_name: str = Field(min_length=1, max_length=200)

    # Law 6/2025 art. 4(1): the consulting exclusion. The threshold itself is in the rules file.
    is_professional_consulting: bool = False
    top_two_clients_share: Share | None = Field(
        default=None, description="Share of turnover (0 to 1) from the two largest clients"
    )

    # Law 6/2025 art. 10: the one-time 20% excess over the cap within five years.
    joined_simplified_year: Year | None = None
    excess_already_used: bool = False

    # Law 6/2025 art. 3: conditions the owner confirms. None = not answered yet.
    files_returns_on_time: bool | None = None
    uses_e_invoicing: bool | None = None

    @model_validator(mode="after")
    def _consistent(self) -> RegimeInput:
        if self.is_professional_consulting and self.top_two_clients_share is None:
            raise ValueError("top_two_clients_share is required for professional consulting")
        if not self.is_professional_consulting and self.top_two_clients_share is not None:
            raise ValueError("top_two_clients_share only applies to professional consulting")
        if self.joined_simplified_year is not None and self.joined_simplified_year > self.tax_year:
            raise ValueError("joined_simplified_year cannot be after tax_year")
        if self.excess_already_used and self.joined_simplified_year is None:
            raise ValueError("excess_already_used needs joined_simplified_year")
        return self

    @property
    def net_profit(self) -> Decimal:
        """Turnover minus deductible costs. Negative means a loss."""
        return self.annual_turnover - self.deductible_costs

    @property
    def profit_margin(self) -> Decimal | None:
        """Net profit / turnover, unrounded. None when there is no turnover."""
        if self.annual_turnover == 0:
            return None
        return self.net_profit / self.annual_turnover


# ---------------------------------------------------------------- output


class CalculationStep(_Output):
    """One line of the 'show your work' trace shown to the user."""

    label: str = Field(min_length=1)
    formula: str = Field(min_length=1, description="e.g. '1,000,000 * 0.5%'")
    amount: Money
    rule_ids: tuple[str, ...] = ()


class RegimeResult(_Output):
    regime: Regime
    tax: Money = Field(ge=0)
    steps: tuple[CalculationStep, ...] = Field(min_length=1)


class EligibilityCheck(_Output):
    rule_id: str
    passed: bool | None = Field(description="None = depends on a fact the owner must confirm")
    detail: str = Field(min_length=1)


class Eligibility(_Output):
    checks: tuple[EligibilityCheck, ...] = Field(min_length=1)

    @computed_field
    @property
    def eligible(self) -> bool:
        """Only a failed check blocks. Unconfirmed checks are shown, not blocking."""
        return all(c.passed is not False for c in self.checks)

    @computed_field
    @property
    def blocking(self) -> tuple[str, ...]:
        return tuple(c.rule_id for c in self.checks if c.passed is False)

    @computed_field
    @property
    def to_confirm(self) -> tuple[str, ...]:
        return tuple(c.rule_id for c in self.checks if c.passed is None)


class BreakEven(_Output):
    margin: Decimal | None = Field(
        ge=0, le=1, description="Profit margin where both regimes cost the same; None = never"
    )
    profit: Money | None = None
    explanation: str = Field(min_length=1)


class RegimeComparison(_Output):
    input: RegimeInput
    eligibility: Eligibility
    standard: RegimeResult
    simplified: RegimeResult | None
    break_even: BreakEven | None
    rules_used: tuple[RuleUsed, ...] = Field(min_length=1)
    warnings: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()
    disclaimer: str = DISCLAIMER

    @model_validator(mode="after")
    def _consistent(self) -> RegimeComparison:
        if self.standard.regime is not Regime.STANDARD:
            raise ValueError("standard result must be for the standard regime")
        if self.simplified is not None and self.simplified.regime is not Regime.SIMPLIFIED:
            raise ValueError("simplified result must be for the simplified regime")
        if self.eligibility.eligible != (self.simplified is not None):
            raise ValueError("a simplified result exists if and only if the business is eligible")
        if self.simplified is None and self.break_even is not None:
            raise ValueError("break-even needs a simplified result")
        return self

    @computed_field
    @property
    def difference(self) -> Decimal | None:
        """Standard minus simplified. Positive = the simplified regime saves money."""
        if self.simplified is None:
            return None
        return self.standard.tax - self.simplified.tax

    @computed_field
    @property
    def cheaper_regime(self) -> Regime | None:
        """None when not eligible or when both cost the same."""
        diff = self.difference
        if diff is None or diff == 0:
            return None
        return Regime.SIMPLIFIED if diff > 0 else Regime.STANDARD

    @computed_field
    @property
    def standard_effective_rate(self) -> Decimal | None:
        """Standard tax as a share of turnover, for comparing like with like."""
        return _share(self.standard.tax, self.input.annual_turnover)

    @computed_field
    @property
    def simplified_effective_rate(self) -> Decimal | None:
        if self.simplified is None:
            return None
        return _share(self.simplified.tax, self.input.annual_turnover)


def _share(tax: Decimal, turnover: Decimal) -> Decimal | None:
    if turnover == 0:
        return None
    return (tax / turnover).quantize(Decimal("0.0001"))
