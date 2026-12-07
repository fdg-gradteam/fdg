from datetime import date
from decimal import Decimal

import pytest

from fdg.forecast.io import BOM, HistoryFileError, load_history_csv

GOOD = """month,revenue,variable_costs,fixed_costs
2026-01,"100,000",40000,30000
2026-02,110000,44000,30000
2026-03,120000.50,48000,30000
"""


def test_reads_a_good_file_with_thousand_separators():
    h = load_history_csv(GOOD)
    assert len(h.rows) == 3
    assert h.rows[0].month == date(2026, 1, 1)
    assert h.rows[0].revenue == Decimal("100000")
    assert h.rows[2].revenue == Decimal("120000.50")


def test_excel_bom_and_empty_last_lines_are_fine():
    h = load_history_csv(BOM + GOOD + ",,,\n\n")
    assert len(h.rows) == 3


def test_missing_column_is_named():
    with pytest.raises(HistoryFileError, match="fixed_costs"):
        load_history_csv("month,revenue,variable_costs\n2026-01,1,1\n")


def test_bad_number_says_row_and_column():
    bad = GOOD.replace("44000", "44k")
    with pytest.raises(HistoryFileError, match="Row 3, column 'variable_costs'"):
        load_history_csv(bad)


def test_bad_month_format():
    with pytest.raises(HistoryFileError, match="2026-01"):
        load_history_csv(GOOD.replace("2026-02", "Feb 2026"))


def test_gap_in_months_is_refused():
    with pytest.raises(HistoryFileError, match="consecutive"):
        load_history_csv(GOOD.replace("2026-02", "2026-04").replace("2026-03", "2026-05"))
