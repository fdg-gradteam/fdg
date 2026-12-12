from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st
from pydantic import ValidationError

from fdg.compliance.tax_regime.models import (
    DISCLAIMER,
    BreakEven,
    CalculationStep,
    Eligibility,
    EligibilityCheck,
    EntityType,
    Regime,
    RegimeComparison,
    RegimeInput,
    RegimeResult,
)
from fdg.compliance.tax_rules import RuleUsed

# ---------------------------------------------------------------- helpers


def make_input(**overrides):
    data = {
        "entity_type": EntityType.COMPANY,
        "tax_year": 2026,
        "annual_turnover": Decimal("1000000"),
        "deductible_costs": Decimal("900000"),
        "activity_code": "4711",
        "activity_name": "Retail sale in non-specialised stores",
    }
    data.update(overrides)
    return RegimeInput(**data)


def make_result(regime, tax):
    step = CalculationStep(label="tax", formula="x", amount=Decimal(tax), rule_ids=("R-1",))
    return RegimeResult(regime=regime, tax=Decimal(tax), steps=(step,))


def make_eligibility(*passed):
    return Eligibility(
        checks=tuple(
            EligibilityCheck(rule_id=f"R-{i}", passed=p, detail="d") for i, p in enumerate(passed)
        )
    )


RULE = RuleUsed(id="R-1", source="s", source_date="2025-02-12", status="confirmed")


def make_comparison(std_tax="22500", simp_tax="5000", eligible=True, **overrides):
    data = {
        "input": make_input(),
        "eligibility": make_eligibility(eligible),
        "standard": make_result(Regime.STANDARD, std_tax),
        "simplified": make_result(Regime.SIMPLIFIED, simp_tax) if eligible else None,
        "break_even": None,
        "rules_used": (RULE,),
    }
    data.update(overrides)
    return RegimeComparison(**data)


# ---------------------------------------------------------------- input: values


def test_net_profit_and_margin():
    data = make_input()
    assert data.net_profit == Decimal("100000")
    assert data.profit_margin == Decimal("0.1")


def test_loss_is_allowed_and_gives_negative_profit():
    data = make_input(annual_turnover=Decimal("100"), deductible_costs=Decimal("250"))
    assert data.net_profit == Decimal("-150")
    assert data.profit_margin == Decimal("-1.5")


def test_margin_is_none_without_turnover():
    data = make_input(annual_turnover=Decimal("0"), deductible_costs=Decimal("0"))
    assert data.profit_margin is None


@given(
    turnover=st.decimals(min_value=0, max_value=10**12 - 1, places=2),
    costs=st.decimals(min_value=0, max_value=10**12 - 1, places=2),
)
def test_net_profit_is_always_exact(turnover, costs):
    data = make_input(annual_turnover=turnover, deductible_costs=costs)
    assert data.net_profit + data.deductible_costs == data.annual_turnover


# ---------------------------------------------------------------- input: refused


@pytest.mark.parametrize(
    "overrides",
    [
        {"annual_turnover": Decimal("-1")},
        {"deductible_costs": Decimal("-0.01")},
        {"annual_turnover": Decimal("10.005")},  # more than 2 decimal places
        {"annual_turnover": Decimal("1000000000000.00")},  # more than 14 digits
        {"activity_code": "47"},
        {"activity_code": "47A1"},
        {"activity_name": "   "},
        {"tax_year": 1999},
        {"entity_type": "partnership"},
    ],
)
def test_bad_values_are_refused(overrides):
    with pytest.raises(ValidationError):
        make_input(**overrides)


def test_misspelled_field_is_refused():
    with pytest.raises(ValidationError, match="annual_turnvoer"):
        make_input(annual_turnvoer=Decimal("1"))


def test_input_cannot_be_changed_after_creation():
    data = make_input()
    with pytest.raises(ValidationError):
        data.annual_turnover = Decimal("5")


def test_text_is_stripped():
    assert make_input(activity_name="  Retail  ").activity_name == "Retail"


# ---------------------------------------------------------------- input: cross-field rules


def test_consulting_needs_client_share():
    with pytest.raises(ValidationError, match="top_two_clients_share is required"):
        make_input(is_professional_consulting=True)


def test_client_share_without_consulting_is_refused():
    with pytest.raises(ValidationError, match="only applies"):
        make_input(top_two_clients_share=Decimal("0.5"))


def test_client_share_must_be_between_0_and_1():
    with pytest.raises(ValidationError):
        make_input(is_professional_consulting=True, top_two_clients_share=Decimal("1.2"))


def test_consulting_with_share_is_accepted():
    data = make_input(is_professional_consulting=True, top_two_clients_share=Decimal("0.9"))
    assert data.top_two_clients_share == Decimal("0.9")


def test_join_year_cannot_be_after_tax_year():
    with pytest.raises(ValidationError, match="after tax_year"):
        make_input(joined_simplified_year=2027)


def test_excess_needs_join_year():
    with pytest.raises(ValidationError, match="needs joined_simplified_year"):
        make_input(excess_already_used=True)


def test_input_survives_json_round_trip():
    data = make_input(is_professional_consulting=True, top_two_clients_share=Decimal("0.25"))
    assert RegimeInput.model_validate_json(data.model_dump_json()) == data


# ---------------------------------------------------------------- output: eligibility


def test_only_a_failed_check_blocks():
    assert make_eligibility(True, None).eligible is True
    assert make_eligibility(True, False).eligible is False


def test_eligibility_lists_blocking_and_unconfirmed_checks():
    eligibility = make_eligibility(True, False, None)
    assert eligibility.blocking == ("R-1",)
    assert eligibility.to_confirm == ("R-2",)


# ---------------------------------------------------------------- output: comparison


def test_difference_and_cheaper_regime_are_computed():
    result = make_comparison(std_tax="22500", simp_tax="5000")
    assert result.difference == Decimal("17500")
    assert result.cheaper_regime is Regime.SIMPLIFIED


def test_standard_can_be_cheaper():
    result = make_comparison(std_tax="0", simp_tax="5000")
    assert result.difference == Decimal("-5000")
    assert result.cheaper_regime is Regime.STANDARD


def test_equal_tax_has_no_cheaper_regime():
    assert make_comparison(std_tax="5000", simp_tax="5000").cheaper_regime is None


def test_effective_rates_are_tax_over_turnover():
    result = make_comparison(std_tax="22500", simp_tax="5000")
    assert result.standard_effective_rate == Decimal("0.0225")
    assert result.simplified_effective_rate == Decimal("0.0050")


def test_not_eligible_has_no_simplified_numbers():
    result = make_comparison(eligible=False)
    assert result.simplified is None
    assert result.difference is None
    assert result.cheaper_regime is None


def test_eligible_without_simplified_result_is_refused():
    with pytest.raises(ValidationError, match="if and only if"):
        make_comparison(simplified=None)


def test_not_eligible_with_simplified_result_is_refused():
    with pytest.raises(ValidationError, match="if and only if"):
        make_comparison(eligible=False, simplified=make_result(Regime.SIMPLIFIED, "1"))


def test_result_in_the_wrong_slot_is_refused():
    with pytest.raises(ValidationError, match="standard result"):
        make_comparison(standard=make_result(Regime.SIMPLIFIED, "1"))


def test_break_even_needs_simplified_result():
    be = BreakEven(margin=None, explanation="never")
    with pytest.raises(ValidationError, match="break-even"):
        make_comparison(eligible=False, break_even=be)


@pytest.mark.parametrize(
    "bad",
    [
        {"tax": Decimal("-1")},
        {"tax": Decimal("1.001")},
        {"steps": ()},
    ],
)
def test_bad_regime_result_is_refused(bad):
    data = {
        "regime": Regime.STANDARD,
        "tax": Decimal("1"),
        "steps": make_result(Regime.STANDARD, "1").steps,
    }
    data.update(bad)
    with pytest.raises(ValidationError):
        RegimeResult(**data)


def test_comparison_always_carries_the_disclaimer():
    assert make_comparison().disclaimer == DISCLAIMER


def test_comparison_survives_json_round_trip():
    result = make_comparison(
        break_even=BreakEven(margin=Decimal("0.0222"), profit=Decimal("22222.22"), explanation="e")
    )
    again = RegimeComparison.model_validate_json(result.model_dump_json())
    assert again == result
    assert again.cheaper_regime is Regime.SIMPLIFIED
