"""The Deal Evaluator as a tool the advisor agent can call. Plain types in, JSON-safe dict out."""

from __future__ import annotations

from dataclasses import asdict

from evaluator import evaluate_deal
from history import HistoryFileError, load_deal_history
from models import Deal
from policy import load_policy
from pydantic import ValidationError


def evaluate_deal_tool(deal_json: str, history_csv: str | None = None) -> dict:
    """Check a sales deal before approval: the real profit after discount, cost to serve and
    payment term, the company's limits, the customer's payment record, and whether the deal
    is unusual. Use when the user asks whether to accept a deal, an order or a discount.
    Every number in the result comes from this tool; quote them as they are.

    Args:
        deal_json: JSON with deal_id, customer, deal_date (YYYY-MM-DD), lines (product,
            quantity, unit_list_price, discount_pct, unit_cost), freight_cost,
            other_cost_to_serve, payment_days. Money as strings, e.g. "1250.50".
        history_csv: past deals as CSV text, or None to check the deal alone.
    """
    try:
        deal = Deal.model_validate_json(deal_json)
        history = load_deal_history(history_csv) if history_csv is not None else None
    except ValidationError as e:
        first = e.errors()[0]
        where = ".".join(str(p) for p in first["loc"]) or "deal"
        return {"error": f"{where}: {first['msg']}"}
    except HistoryFileError as e:
        return {"error": str(e)}

    report = evaluate_deal(deal, load_policy(), history)
    e = report.economics
    return {
        "deal_id": deal.deal_id,
        "customer": deal.customer,
        "verdict": report.verdict,
        "verdict_ar": report.verdict_ar,
        "waterfall": [{"step": s.label, "amount": str(s.amount)} for s in e.waterfall()],
        "pocket_margin_pct": None if e.pocket_margin_pct is None else str(e.pocket_margin_pct),
        "discount_pct": None if e.discount_pct is None else str(e.discount_pct),
        "flags": [asdict(f) for f in report.flags],
        "customer_record": None
        if report.customer is None
        else {k: (None if v is None else str(v)) for k, v in asdict(report.customer).items()},
        "unusual": None if report.unusual is None else asdict(report.unusual),
        "policy_warnings": report.policy_warnings,
        "note": "FDG بيدي توصية؛ القرار للمدير.",
    }
