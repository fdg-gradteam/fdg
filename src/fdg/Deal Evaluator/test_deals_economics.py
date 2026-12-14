from decimal import Decimal

from economics import evaluate_economics
from models import Deal
from policy import load_policy

POLICY = load_policy()  # yearly cost of money 25%


def make(lines, freight="0", other="0", days=0):
    return Deal.model_validate(
        {
            "deal_id": "D-1",
            "customer": "Nile Foods",
            "deal_date": "2026-12-01",
            "lines": lines,
            "freight_cost": freight,
            "other_cost_to_serve": other,
            "payment_days": days,
        }
    )


def line(qty, price, cost, disc="0", product="Oil 1L"):
    return {
        "product": product,
        "quantity": qty,
        "unit_list_price": price,
        "unit_cost": cost,
        "discount_pct": disc,
    }


def test_waterfall_by_hand():
    # 1000 x 100 = 100,000 list; 10% discount = 10,000; net 90,000
    # cost 1000 x 60 = 60,000; freight 2,000; other 1,000
    # financing: 90,000 x 25% x 73 / 365 = 4,500.00
    # pocket: 90,000 - 60,000 - 2,000 - 1,000 - 4,500 = 22,500 -> 25.00% of net
    e = evaluate_economics(make([line("1000", "100", "60", "10")], "2000", "1000", 73), POLICY)
    assert e.list_revenue == Decimal("100000.00")
    assert e.discount == Decimal("10000.00")
    assert e.net_revenue == Decimal("90000.00")
    assert e.financing_cost == Decimal("4500.00")
    assert e.pocket_margin == Decimal("22500.00")
    assert e.pocket_margin_pct == Decimal("25.00")
    assert e.discount_pct == Decimal("10.00")


def test_waterfall_steps_add_up_to_pocket_margin():
    e = evaluate_economics(make([line("7", "333.33", "100", "3.5")], "45.5", "0", 45), POLICY)
    steps = {s.key: s.amount for s in e.waterfall()}
    taken = sum(
        v for k, v in steps.items() if k not in ("list_revenue", "net_revenue", "pocket_margin")
    )
    assert steps["list_revenue"] + taken == steps["pocket_margin"]


def test_cash_deal_has_no_financing_cost():
    e = evaluate_economics(make([line("10", "100", "50")], days=0), POLICY)
    assert e.financing_cost == Decimal("0.00")
    assert e.pocket_margin == Decimal("500.00")


def test_line_sold_below_cost_is_named():
    lines = [line("10", "100", "50", product="Oil"), line("10", "100", "95", "10", "Rice")]
    e = evaluate_economics(make(lines), POLICY)
    assert e.lines_below_cost == ["Rice"]  # 100 - 10% = 90 < 95


def test_free_deal_has_no_percentages():
    e = evaluate_economics(make([line("1", "0", "10")]), POLICY)
    assert e.pocket_margin_pct is None
    assert e.discount_pct is None
    assert e.pocket_margin == Decimal("-10.00")
