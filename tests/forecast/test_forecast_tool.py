import json

from fdg.forecast.tool import forecast_what_if_tool

CSV = "month,revenue,variable_costs,fixed_costs\n" + "".join(
    f"2026-{m:02d},100000,40000,30000\n" for m in range(1, 7)
)


def test_tool_returns_json_safe_result():
    out = forecast_what_if_tool(CSV, horizon_months=3, opening_cash="10000", price_change_pct="10")
    json.dumps(out)  # must not raise
    assert out["total_profit"] == "120000.00"  # (110,000 - 40,000 - 30,000) x 3
    assert out["ending_cash"] == "130000.00"
    assert out["methods"]["revenue"] == "naive_last"
    assert out["disclaimer"]


def test_tool_explains_a_bad_file_instead_of_crashing():
    out = forecast_what_if_tool("month,revenue\n2026-01,5\n")
    assert "Missing columns" in out["error"]
