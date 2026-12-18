"""Run the Deal Evaluator golden cases and the unusual-deal comparison, and save the result.

Usage: python run_eval.py
Writes results/<date>.md and exits with code 1 if a golden case fails.

Part 2 compares our robust z-score with Isolation Forest (Liu et al., 2008) on made-up deals:
200 ordinary ones shaped like the demo history, plus 20 with one strange value. The score is
average precision (the area under the precision-recall curve), the right measure when the
cases we look for are rare (Saito & Rehmsmeier, 2015). The seed is fixed: same data every run.
"""

from __future__ import annotations

import random
import subprocess
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

import numpy as np
import yaml
from anomaly import CUTOFF, DealPoint, UnusualDealDetector, _value
from evaluator import evaluate_deal
from history import demo_history_csv, load_deal_history
from models import Deal
from policy import load_policy
from sklearn.ensemble import IsolationForest
from sklearn.metrics import average_precision_score

HERE = Path(__file__).resolve().parent
FIELDS = ["pocket_margin_pct", "discount_pct", "payment_days", "net_revenue"]


def run_golden(cases: list[dict]) -> tuple[list[str], int]:
    policy, history = load_policy(), load_deal_history(demo_history_csv())
    rows, failed = [], 0
    for c in cases:
        deal = Deal.model_validate(
            {
                "deal_id": c["id"],
                "customer": c["customer"],
                "deal_date": "2026-12-01",
                "lines": c["lines"],
                "freight_cost": c.get("freight_cost", "0"),
                "payment_days": c["payment_days"],
            }
        )
        report = evaluate_deal(deal, policy, history if c["history"] == "demo" else None)
        got_flags = sorted(f.code for f in report.flags)
        got_margin = str(report.economics.pocket_margin_pct)
        want = c["expect"]
        ok = (
            report.verdict == want["verdict"]
            and got_margin == want["pocket_margin_pct"]
            and got_flags == sorted(want["flags"])
        )
        failed += not ok
        rows.append(
            f"| {c['id']} | {c['about']} | {c['status']} | {want['verdict']} / {report.verdict} "
            f"| {want['pocket_margin_pct']} / {got_margin} | {', '.join(got_flags) or '-'} "
            f"| {'PASS' if ok else 'FAIL'} |"
        )
    return rows, failed


def made_up_deals(seed: int = 6) -> tuple[list[DealPoint], list[int]]:
    rng = random.Random(seed)

    def ordinary() -> list:
        return [
            Decimal(str(round(rng.uniform(14, 30), 2))),
            Decimal(rng.choice([0, 2, 3, 5, 7, 8])),
            rng.choice([0, 30, 45, 60]),
            Decimal(rng.randrange(20000, 150000, 500)),
        ]

    points, labels = [], []
    for _ in range(200):
        points.append(DealPoint(*ordinary()))
        labels.append(0)
    for i in range(20):
        v = ordinary()
        kind = i % 4  # five strange deals of each kind
        if kind == 0:
            v[0] = Decimal(str(round(rng.uniform(-10, 8), 2)))  # margin far too low
        elif kind == 1:
            v[1] = Decimal(str(round(rng.uniform(15, 35), 2)))  # discount far too high
        elif kind == 2:
            v[2] = rng.choice([120, 150, 180])  # payment term far too long
        else:
            v[3] = Decimal(rng.choice([1500000, 3000000, 2000]))  # size far off
        points.append(DealPoint(*v))
        labels.append(1)
    return points, labels


def compare_detectors() -> list[str]:
    history = load_deal_history(demo_history_csv())
    points, labels = made_up_deals()

    ours = UnusualDealDetector(history)
    ours_scores = ours.scores(points)
    ours_flags = [s > CUTOFF for s in ours_scores]

    def matrix(items) -> np.ndarray:
        return np.array([[_value(p, f) for f in FIELDS] for p in items])

    forest = IsolationForest(n_estimators=200, contamination=0.05, random_state=0)
    forest.fit(matrix(history))
    forest_scores = -forest.score_samples(matrix(points))
    forest_flags = forest.predict(matrix(points)) == -1

    def line(name: str, scores, flags) -> str:
        ap = average_precision_score(labels, scores)
        caught = sum(f and y for f, y in zip(flags, labels, strict=True))
        false_alarms = sum(f and not y for f, y in zip(flags, labels, strict=True))
        return f"| {name} | {ap:.2f} | {caught} of 20 | {false_alarms} of 200 |"

    return [
        "| Method | Average precision | Strange deals caught | Ordinary deals flagged |",
        "| --- | --- | --- | --- |",
        line(f"Robust z-score (cut-off {CUTOFF})", ours_scores, ours_flags),
        line("Isolation Forest (contamination 0.05)", forest_scores, forest_flags),
    ]


def main() -> int:
    golden = yaml.safe_load((HERE / "golden_cases.yaml").read_text(encoding="utf-8"))
    rows, failed = run_golden(golden["cases"])
    commit = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True
    ).stdout.strip()
    lines = [
        f"# Deal Evaluator evaluation, {date.today()}",
        "",
        f"Commit: {commit}.",
        f"Golden cases: passed {len(rows) - failed} of {len(rows)}.",
        "",
        "| Case | About | Status | Verdict (want / got) | Margin % (want / got) | Flags | Result |",
        "| --- | --- | --- | --- | --- | --- | --- |",
        *rows,
        "",
        "## Unusual deals: robust z-score vs Isolation Forest",
        "",
        *compare_detectors(),
        "",
    ]
    report = "\n".join(lines)
    out = HERE / "results" / f"{date.today()}.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text(report, encoding="utf-8")
    print(report)
    print(f"Saved to {out}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
