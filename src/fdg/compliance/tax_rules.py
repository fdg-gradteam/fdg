"""Load the dated, sourced tax rules from rules/tax_rules.yaml."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, field_validator

DEFAULT_RULES_PATH = Path(__file__).resolve().parents[3] / "rules" / "tax_rules.yaml"


class TaxRule(BaseModel):
    id: str
    description: str
    value: Any
    source: str
    source_date: date
    status: Literal["confirmed", "to_verify"]

    @field_validator("source")
    @classmethod
    def source_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("every rule needs a source")
        return v

    @property
    def is_confirmed(self) -> bool:
        return self.status == "confirmed"


class RuleUsed(BaseModel):
    """What a result shows the user about each rule it relied on."""

    id: str
    source: str
    source_date: date
    status: str


class TaxRuleSet(BaseModel):
    version: int
    rules: dict[str, TaxRule]

    def get(self, rule_id: str) -> TaxRule:
        try:
            return self.rules[rule_id]
        except KeyError:
            raise KeyError(f"rule {rule_id} is missing from the rules file") from None

    def decimal(self, rule_id: str) -> Decimal:
        return Decimal(str(self.get(rule_id).value))

    def brackets(self, rule_id: str) -> list[tuple[Decimal | None, Decimal]]:
        rows = self.get(rule_id).value
        return [
            (None if r["up_to"] is None else Decimal(str(r["up_to"])), Decimal(str(r["rate"])))
            for r in rows
        ]

    def used(self, *rule_ids: str) -> list[RuleUsed]:
        return [
            RuleUsed(id=r.id, source=r.source, source_date=r.source_date, status=r.status)
            for r in (self.get(i) for i in rule_ids)
        ]


def load_rules(path: Path | str = DEFAULT_RULES_PATH) -> TaxRuleSet:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    rules = [TaxRule(**r) for r in raw["rules"]]
    ids = [r.id for r in rules]
    duplicates = {i for i in ids if ids.count(i) > 1}
    if duplicates:
        raise ValueError(f"duplicate rule ids: {sorted(duplicates)}")
    return TaxRuleSet(version=raw["version"], rules={r.id: r for r in rules})
