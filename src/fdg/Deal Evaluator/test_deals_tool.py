import json

from history import demo_history_csv
from tool import evaluate_deal_tool

DEAL = {
    "deal_id": "D-100",
    "customer": "Delta Trading",
    "deal_date": "2026-12-01",
    "lines": [
        {
            "product": "Oil 1L",
            "quantity": "600",
            "unit_list_price": "100",
            "unit_cost": "70",
            "discount_pct": "5",
        }
    ],
    "payment_days": 30,
}


def test_tool_returns_json_safe_strings():
    out = evaluate_deal_tool(json.dumps(DEAL), demo_history_csv())
    json.dumps(out)  # must not raise: the agent's fact book needs plain JSON
    assert out["verdict"] == "review"
    assert out["pocket_margin_pct"] == "24.26"
    assert out["waterfall"][-1] == {"step": "الربح الحقيقي", "amount": "13828.77"}
    assert [f["code"] for f in out["flags"]] == ["CUSTOMER_PAYS_LATE"]
    assert out["customer_record"]["past_deals"] == "7"


def test_tool_without_history():
    out = evaluate_deal_tool(json.dumps(DEAL))
    assert out["verdict"] == "approve"
    assert out["customer_record"] is None


def test_bad_deal_returns_error_with_field():
    bad = dict(DEAL, payment_days=-1)
    assert evaluate_deal_tool(json.dumps(bad))["error"].startswith("payment_days:")
    assert "error" in evaluate_deal_tool("not json")


def test_bad_history_returns_error():
    out = evaluate_deal_tool(json.dumps(DEAL), "deal_id\nP-1\n")
    assert "Missing columns" in out["error"]
