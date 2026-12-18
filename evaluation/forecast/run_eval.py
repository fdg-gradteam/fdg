"""Run the Forecast & What-if golden cases and save the result.

Usage:  uv run python evaluation/forecast/run_eval.py
Writes evaluation/forecast/results/<date>.md and exits with code 1 if any case fails.
"""

from __future__ import annotations

import subprocess
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

import yaml

from fdg.forecast import History, Scenario, forecast_history, load_history_csv, run_scenario
from fdg.forecast.methods import naive_last
from fdg.forecast.models import Baseline, money

HERE = Path(__file__).resolve().parent
ZERO = Decimal("0")


def flat_baseline(spec: dict) -> Baseline:
    n = spec["months"]
    return Baseline(
        months=[date(2027 + i // 12, i % 12 + 1, 1) for i in range(n)],
        revenue=[Decimal(spec["revenue"])] * n,
        variable_costs=[Decimal(spec["variable_costs"])] * n,
        fixed_costs=[Decimal(spec["fixed_costs"])] * n,
    )


def mape(predicted: list[Decimal], actual: list[Decimal]) -> Decimal:
    """Mean absolute percentage error, in percent."""
    errors = [abs(p - a) / a * 100 for p, a in zip(predicted, actual, strict=True)]
    return money(sum(errors, ZERO) / len(errors))


def run_scenarios(cases: list[dict]) -> tuple[list[str], int]:
    rows, failed = [], 0
    for c in cases:
        r = run_scenario(
            flat_baseline(c["baseline"]), Scenario(**c["scenario"]), Decimal(c["opening_cash"])
        )
        exp = c["expected"]
        neg = None if r.first_negative_cash_month is None else str(r.first_negative_cash_month)
        ok = (
            r.total_profit == Decimal(exp["total_profit"])
            and r.ending_cash == Decimal(exp["ending_cash"])
            and neg == exp["first_negative_cash_month"]
        )
        failed += not ok
        rows.append(
            f"| {c['id']} | {c['status']} | {exp['total_profit']} | {r.total_profit} "
            f"| {exp['ending_cash']} | {r.ending_cash} "
            f"| {exp['first_negative_cash_month'] or '-'} | {neg or '-'} "
            f"| {'PASS' if ok else 'FAIL'} |"
        )
    return rows, failed


def run_accuracy(spec: dict) -> tuple[list[str], int]:
    hide = spec["hide_months"]
    rows, failed = [], 0
    for c in spec["cases"]:
        full = load_history_csv((HERE / "data" / c["file"]).read_text(encoding="utf-8"))
        train = History(rows=full.rows[:-hide])
        actual = full.series("revenue")[-hide:]
        baseline = forecast_history(train, horizon=hide)
        fdg = mape(baseline.revenue, actual)
        naive = mape(naive_last(train.series("revenue"), hide), actual)
        ok = fdg < naive and fdg <= Decimal(c["max_mape"])
        failed += not ok
        rows.append(
            f"| {c['id']} | {c['file']} | {baseline.details[0].method} | {fdg}% | {naive}% "
            f"| {c['max_mape']}% | {'PASS' if ok else 'FAIL'} |"
        )
    return rows, failed


def main() -> int:
    golden = yaml.safe_load((HERE / "golden_cases.yaml").read_text(encoding="utf-8"))
    s_rows, s_failed = run_scenarios(golden["scenarios"])
    a_rows, a_failed = run_accuracy(golden["accuracy"])
    commit = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=HERE
    ).stdout.strip()
    s_total, a_total = len(s_rows), len(a_rows)
    report = "\n".join(
        [
            f"# Forecast & What-if evaluation, {date.today()}",
            "",
            f"Commit: {commit}.",
            f"Scenarios: passed {s_total - s_failed} of {s_total}.",
            f"Accuracy: passed {a_total - a_failed} of {a_total}.",
            "",
            "## Scenarios",
            "",
            "| Case | Status | Expected profit | Got | Expected cash | Got "
            "| Expected cash below zero | Got | Result |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
            *s_rows,
            "",
            f"## Accuracy (last {golden['accuracy']['hide_months']} months hidden, revenue)",
            "",
            "| Case | File | Method | FDG error | Naive error | Limit | Result |",
            "| --- | --- | --- | --- | --- | --- | --- |",
            *a_rows,
            "",
        ]
    )
    out = HERE / "results" / f"{date.today()}.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text(report, encoding="utf-8", newline="\n")
    print(report)
    print(f"Saved to {out}")
    return 1 if s_failed or a_failed else 0


if __name__ == "__main__":
    sys.exit(main())
