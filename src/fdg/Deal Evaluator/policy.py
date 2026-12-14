"""Load the company's deal policy from rules/deal_policy.yaml."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, field_validator

DEFAULT_POLICY_PATH = Path(__file__).resolve().parent / "deal_policy.yaml"

REQUIRED = {
    "DEAL-MARGIN-REJECT-001",
    "DEAL-MARGIN-REVIEW-001",
    "DEAL-DISCOUNT-MAX-001",
    "DEAL-PAYDAYS-MAX-001",
    "DEAL-FINRATE-001",
    "DEAL-LATE-DAYS-001",
    "DEAL-CONCENTRATION-001",
    "DEAL-ANOMALY-MIN-HISTORY-001",
}


class PolicyRule(BaseModel):
    id: str
    description: str
    value: Decimal
    source: str
    source_date: date
    status: Literal["default", "confirmed"]

    @field_validator("value", mode="before")
    @classmethod
    def no_float(cls, v: object) -> object:
        if isinstance(v, float):
            raise ValueError('write the value as a string, e.g. "15", so it stays exact')
        return v


class DealPolicy(BaseModel):
    version: int
    rules: dict[str, PolicyRule]

    def value(self, rule_id: str) -> Decimal:
        return self.rules[rule_id].value

    @property
    def unconfirmed(self) -> list[str]:
        """Rule ids still on FDG's default value."""
        return sorted(r.id for r in self.rules.values() if r.status != "confirmed")


def load_policy(path: Path = DEFAULT_POLICY_PATH) -> DealPolicy:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    rules = [PolicyRule.model_validate(r) for r in raw["rules"]]
    by_id = {r.id: r for r in rules}
    if len(by_id) != len(rules):
        raise ValueError("two rules in the policy file have the same id")
    missing = REQUIRED - by_id.keys()
    if missing:
        raise ValueError(f"policy file is missing: {', '.join(sorted(missing))}")
    margin_reject = by_id["DEAL-MARGIN-REJECT-001"].value
    if margin_reject > by_id["DEAL-MARGIN-REVIEW-001"].value:
        raise ValueError("DEAL-MARGIN-REJECT-001 must not be above DEAL-MARGIN-REVIEW-001")
    return DealPolicy(version=raw["version"], rules=by_id)
