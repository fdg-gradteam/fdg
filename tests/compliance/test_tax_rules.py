from decimal import Decimal

import pytest

from fdg.compliance.tax_rules import load_rules


def test_rules_file_loads_and_every_rule_has_a_source():
    rules = load_rules()
    assert rules.rules, "rules file is empty"
    for rule in rules.rules.values():
        assert rule.source.strip()
        assert rule.status in ("confirmed", "to_verify")


def test_rates_load_as_exact_decimals():
    rules = load_rules()
    assert rules.decimal("CIT-RATE-001") == Decimal("0.225")
    assert rules.brackets("SIMP-BRACKETS-001")[0] == (Decimal("500000"), Decimal("0.004"))


def test_missing_rule_gives_a_clear_error():
    with pytest.raises(KeyError, match="NOPE-001"):
        load_rules().get("NOPE-001")


def test_duplicate_ids_are_refused(tmp_path):
    f = tmp_path / "rules.yaml"
    rule = (
        "  - {id: A-1, description: d, value: '1', source: s, "
        "source_date: 2025-01-01, status: to_verify}\n"
    )
    f.write_text("version: 1\nrules:\n" + rule + rule, encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate"):
        load_rules(f)


def test_rule_without_source_is_refused(tmp_path):
    f = tmp_path / "rules.yaml"
    f.write_text(
        "version: 1\nrules:\n"
        "  - {id: A-1, description: d, value: '1', source: '  ', "
        "source_date: 2025-01-01, status: to_verify}\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="source"):
        load_rules(f)
