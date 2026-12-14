from datetime import date
from decimal import Decimal

import pytest

from history import (
    HistoryFileError,
    customer_stats,
    demo_history_csv,
    load_deal_history,
)

HEADER = (
    "deal_id,deal_date,customer,net_revenue,pocket_margin_pct,discount_pct,payment_days,days_late"
)


def csv_of(*rows):
    return "\n".join([HEADER, *rows]) + "\n"


SMALL = csv_of(
    'P-1,2026-01-10,Nile Foods,"10,000.00",20,0,30,10',
    "P-2,2026-06-10,Nile Foods,30000.00,22,5,30,20",
    "P-3,2026-07-01,Delta Trading,60000.00,18,3,60,",
    "P-4,2025-06-01,Nile Foods,99999.00,25,0,30,90",
)


def test_reads_commas_and_empty_days_late():
    deals = load_deal_history(SMALL)
    assert deals[0].net_revenue == Decimal("10000.00")
    assert deals[2].days_late is None


def test_bad_row_says_where():
    with pytest.raises(HistoryFileError, match="Row 2, column 'net_revenue'"):
        load_deal_history(csv_of("P-1,2026-01-10,Nile Foods,ten,20,0,30,10"))


def test_missing_column_is_named():
    with pytest.raises(HistoryFileError, match="days_late"):
        load_deal_history("deal_id,deal_date,customer\nP-1,2026-01-01,X\n")


def test_customer_stats_by_hand():
    # Nile Foods paid 10, 20 and 90 days late -> average 40.00
    # Last 12 months before 2026-12-01: P-1, P-2 (Nile, 40,000) and P-3 (Delta, 60,000).
    # P-4 is older than 12 months. With a new deal of 20,000:
    # share = (40,000 + 20,000) / (100,000 + 20,000) = 50.00%
    stats = customer_stats(
        load_deal_history(SMALL), "nile foods", date(2026, 12, 1), Decimal("20000")
    )
    assert stats.past_deals == 3
    assert stats.avg_days_late == Decimal("40.00")
    assert stats.revenue_12m == Decimal("40000.00")
    assert stats.share_12m_pct == Decimal("50.00")


def test_new_customer_has_no_payment_record():
    stats = customer_stats(load_deal_history(SMALL), "Giza Retail", date(2026, 12, 1), Decimal("0"))
    assert stats.past_deals == 0
    assert stats.avg_days_late is None


def test_demo_history_loads():
    deals = load_deal_history(demo_history_csv())
    assert len(deals) == 40
