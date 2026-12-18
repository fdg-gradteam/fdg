from decimal import Decimal

import pytest
from pydantic import ValidationError

from models import Deal
from policy import DEFAULT_POLICY_PATH, load_policy


def test_default_policy_loads_with_exact_values():
    policy = load_policy()
    assert policy.value("DEAL-MARGIN-REVIEW-001") == Decimal("15")
    assert policy.value("DEAL-FINRATE-001") == Decimal("25")
    assert len(policy.unconfirmed) == 8  # nothing confirmed by the owner yet


def test_policy_with_missing_rule_is_refused(tmp_path):
    path = tmp_path / "p.yaml"
    path.write_text("version: 1\nrules: []\n", encoding="utf-8")
    with pytest.raises(ValueError, match="missing"):
        load_policy(path)


def test_policy_float_value_is_refused(tmp_path):
    text = DEFAULT_POLICY_PATH.read_text(encoding="utf-8")
    path = tmp_path / "p.yaml"
    path.write_text(text.replace('value: "15"', "value: 15.0"), encoding="utf-8")
    with pytest.raises(ValidationError, match="string"):
        load_policy(path)


def deal(**changes):
    data = {
        "deal_id": "D-1",
        "customer": "Nile Foods",
        "deal_date": "2026-12-01",
        "lines": [
            {"product": "Oil 1L", "quantity": "100", "unit_list_price": "100", "unit_cost": "70"}
        ],
        "payment_days": 30,
    }
    data.update(changes)
    return data


def test_deal_reads_strings_as_exact_decimals():
    d = Deal.model_validate(deal())
    assert d.lines[0].unit_list_price == Decimal("100")
    assert d.lines[0].discount_pct == Decimal("0")


def test_deal_refuses_float_money():
    bad = deal(
        lines=[{"product": "Oil", "quantity": "1", "unit_list_price": 99.9, "unit_cost": "70"}]
    )
    with pytest.raises(ValidationError, match="not a float"):
        Deal.model_validate(bad)


def test_deal_refuses_bad_values():
    with pytest.raises(ValidationError):
        Deal.model_validate(deal(lines=[]))
    with pytest.raises(ValidationError):
        Deal.model_validate(deal(payment_days=-5))
    bad_line = {"product": "Oil", "quantity": "1", "unit_list_price": "100", "unit_cost": "-1"}
    with pytest.raises(ValidationError, match="negative"):
        Deal.model_validate(deal(lines=[bad_line]))
