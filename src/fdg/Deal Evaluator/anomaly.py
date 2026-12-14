"""Is this deal unusual compared with the company's past deals?

Robust z-score (median and MAD) per feature: how far the deal is from a typical past deal,
measured in a way that a few strange old deals can't distort. Above 3.5 = unusual
(Iglewicz & Hoaglin's cut-off). We tested Isolation Forest (Liu et al., 2008) on the same data:
with tens of past deals it flagged many ordinary deals and missed clear outliers.
run_eval.py shows the comparison; it can come back when the history is large.
"""

from __future__ import annotations

import math
import statistics
from dataclasses import dataclass
from decimal import Decimal

from history import PastDeal

# (field, Arabic name). Revenue is compared on a log scale: 10k vs 20k matters like 100k vs 200k.
FEATURES = [
    ("pocket_margin_pct", "هامش الربح"),
    ("discount_pct", "الخصم"),
    ("payment_days", "فترة السداد"),
    ("net_revenue", "حجم الصفقة"),
]
CUTOFF = 3.5
MAD_TO_SD = 1.4826  # makes the MAD comparable to a standard deviation
MEAN_AD_TO_SD = 1.253314  # the same, for the mean absolute deviation (used when MAD is 0)


@dataclass(frozen=True)
class DealPoint:
    pocket_margin_pct: Decimal
    discount_pct: Decimal
    payment_days: int
    net_revenue: Decimal


def _value(p: DealPoint | PastDeal, field: str) -> float:
    v = float(getattr(p, field))
    return math.log1p(max(v, 0.0)) if field == "net_revenue" else v


class UnusualDealDetector:
    def __init__(self, history: list[PastDeal]):
        self.history = history
        self.center: dict[str, float] = {}
        self.scale: dict[str, float] = {}
        for field, _ in FEATURES:
            values = [_value(d, field) for d in history]
            median = statistics.median(values)
            deviations = [abs(v - median) for v in values]
            scale = statistics.median(deviations) * MAD_TO_SD
            if scale == 0:  # e.g. most deals have 30 payment days
                scale = statistics.fmean(deviations) * MEAN_AD_TO_SD
            self.center[field], self.scale[field] = median, scale

    def z(self, point: DealPoint | PastDeal, field: str) -> float:
        distance = _value(point, field) - self.center[field]
        if self.scale[field] == 0:  # every past deal had the same value
            return 0.0 if distance == 0 else math.copysign(math.inf, distance)
        return distance / self.scale[field]

    def scores(self, points: list[DealPoint | PastDeal]) -> list[float]:
        """Higher = more unusual: the largest robust z-score over the features."""
        return [max(abs(self.z(p, f)) for f, _ in FEATURES) for p in points]

    def is_unusual(self, point: DealPoint) -> bool:
        return self.scores([point])[0] > CUTOFF

    def reasons(self, point: DealPoint) -> list[str]:
        out = []
        for field, name in FEATURES:
            z = self.z(point, field)
            if abs(z) <= CUTOFF:
                continue
            value = getattr(point, field)
            past = [getattr(d, field) for d in self.history]
            if z > 0:
                pct = 100 * sum(v < value for v in past) // len(past)
                out.append(f"{name} أعلى من {pct}% من الصفقات اللي فاتت")
            else:
                pct = 100 * sum(v > value for v in past) // len(past)
                out.append(f"{name} أقل من {pct}% من الصفقات اللي فاتت")
        return out


@dataclass(frozen=True)
class UnusualCheck:
    checked: bool
    unusual: bool
    reasons: list[str]
    note: str


def check_unusual(history: list[PastDeal], point: DealPoint, min_history: int) -> UnusualCheck:
    if len(history) < min_history:
        note = f"محتاجين {min_history} صفقة قديمة على الأقل، والموجود {len(history)}."
        return UnusualCheck(False, False, [], note)
    detector = UnusualDealDetector(history)
    if not detector.is_unusual(point):
        return UnusualCheck(True, False, [], "الصفقة شبه الصفقات اللي فاتت.")
    return UnusualCheck(True, True, detector.reasons(point), "الصفقة مختلفة عن الصفقات اللي فاتت.")
