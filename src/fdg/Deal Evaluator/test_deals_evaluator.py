from decimal import Decimal

from evaluator import evaluate_deal
from history import demo_history_csv, load_deal_history
from models import Deal
from policy import load_policy

POLICY = load_policy()
HISTORY = load_deal_history(demo_history_csv())


def make(customer="Nile Foods", price="100", cost="70", disc="5", qty="600", days=30, freight="0"):
    return Deal.model_validate(
        {
            "deal_id": "D-100",
            "customer": customer,
            "deal_date": "2026-12-01",
            "lines": [
                {
                    "product": "Oil 1L",
                    "quantity": qty,
                    "unit_list_price": price,
                    "unit_cost": cost,
                    "discount_pct": disc,
                }
            ],
            "freight_cost": freight,
            "payment_days": days,
        }
    )


def codes(report):
    return [f.code for f in report.flags]


def test_healthy_deal_is_approved():
    # 600 x 100 - 5% = 57,000 net; cost 42,000; financing 57,000 x 25% x 30/365 = 1,171.23
    # pocket 13,828.77 = 24.26% of net
    report = evaluate_deal(make(), POLICY, HISTORY)
    assert report.economics.pocket_margin_pct == Decimal("24.26")
    assert report.verdict == "approve"
    assert codes(report) == []
    assert report.verdict_ar == "موافقة"


def test_low_margin_needs_review_and_very_low_is_rejected():
    assert "MARGIN_LOW" in codes(evaluate_deal(make(cost="80"), POLICY, HISTORY))
    rejected = evaluate_deal(make(cost="92"), POLICY, HISTORY)
    assert rejected.verdict == "reject"
    assert "MARGIN_TOO_LOW" in codes(rejected)


def test_big_discount_and_long_terms_need_review():
    report = evaluate_deal(make(price="130", disc="15", days=90), POLICY, HISTORY)
    assert report.verdict == "review"
    assert {"DISCOUNT_HIGH", "PAYMENT_TERMS_LONG"} <= set(codes(report))


def test_late_paying_customer_needs_review():
    report = evaluate_deal(make(customer="Delta Trading"), POLICY, HISTORY)
    assert "CUSTOMER_PAYS_LATE" in codes(report)
    assert report.customer.avg_days_late > 30


def test_new_customer_is_noted_not_blocked():
    report = evaluate_deal(make(customer="Giza New Co"), POLICY, HISTORY)
    assert codes(report) == ["NEW_CUSTOMER"]
    assert report.verdict == "approve"


def test_without_history_only_the_money_is_checked():
    report = evaluate_deal(make(), POLICY)
    assert codes(report) == ["NO_HISTORY"]
    assert report.customer is None and report.unusual is None


def test_huge_deal_is_unusual_and_concentrated():
    report = evaluate_deal(make(qty="40000"), POLICY, HISTORY)
    assert {"UNUSUAL_DEAL", "CUSTOMER_CONCENTRATION"} <= set(codes(report))


def test_default_policy_shows_a_warning():
    report = evaluate_deal(make(), POLICY, HISTORY)
    assert "8 من حدود السياسة" in report.policy_warnings[0]
