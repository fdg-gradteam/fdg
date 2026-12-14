"""Check a deal against the policy and the history, and recommend approve, review or reject.

FDG recommends; a person decides (Parasuraman et al., 2000). Every flag says which rule
it came from and the numbers behind it, so the manager can disagree with a reason.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from anomaly import DealPoint, UnusualCheck, check_unusual
from economics import Economics, evaluate_economics
from history import CustomerStats, PastDeal, customer_stats
from models import Deal
from policy import DealPolicy

Verdict = Literal["approve", "review", "reject"]
Severity = Literal["reject", "review", "info"]

VERDICT_AR = {"approve": "موافقة", "review": "محتاجة مراجعة مدير", "reject": "رفض"}
RANK = {"info": 0, "review": 1, "reject": 2}


@dataclass(frozen=True)
class Flag:
    code: str
    severity: Severity
    message: str  # Arabic, with the numbers
    rule_id: str | None = None


@dataclass(frozen=True)
class DealReport:
    deal: Deal
    verdict: Verdict
    economics: Economics
    flags: list[Flag]
    customer: CustomerStats | None
    unusual: UnusualCheck | None
    policy_warnings: list[str] = field(default_factory=list)

    @property
    def verdict_ar(self) -> str:
        return VERDICT_AR[self.verdict]


def _margin_flags(e: Economics, policy: DealPolicy) -> list[Flag]:
    if e.pocket_margin_pct is None:
        return [Flag("NO_REVENUE", "reject", "الصفقة مالهاش إيراد.")]
    reject_at = policy.value("DEAL-MARGIN-REJECT-001")
    review_at = policy.value("DEAL-MARGIN-REVIEW-001")
    pct = e.pocket_margin_pct
    if pct < reject_at:
        msg = f"الربح الحقيقي {pct}%، أقل من الحد الأدنى {reject_at}%."
        return [Flag("MARGIN_TOO_LOW", "reject", msg, "DEAL-MARGIN-REJECT-001")]
    if pct < review_at:
        msg = f"الربح الحقيقي {pct}%، أقل من {review_at}% اللي محتاج مراجعة."
        return [Flag("MARGIN_LOW", "review", msg, "DEAL-MARGIN-REVIEW-001")]
    return []


def _terms_flags(deal: Deal, e: Economics, policy: DealPolicy) -> list[Flag]:
    flags = []
    max_discount = policy.value("DEAL-DISCOUNT-MAX-001")
    if e.discount_pct is not None and e.discount_pct > max_discount:
        msg = f"الخصم الكلي {e.discount_pct}%، أكتر من المسموح {max_discount}%."
        flags.append(Flag("DISCOUNT_HIGH", "review", msg, "DEAL-DISCOUNT-MAX-001"))
    max_days = policy.value("DEAL-PAYDAYS-MAX-001")
    if deal.payment_days > max_days:
        msg = (
            f"فترة السداد {deal.payment_days} يوم، أطول من المسموح {max_days} يوم "
            f"(تكلفتها {e.financing_cost} جنيه)."
        )
        flags.append(Flag("PAYMENT_TERMS_LONG", "review", msg, "DEAL-PAYDAYS-MAX-001"))
    if e.lines_below_cost:
        msg = f"منتجات بتتباع بأقل من تكلفتها: {', '.join(e.lines_below_cost)}."
        flags.append(Flag("BELOW_COST", "review", msg))
    return flags


def _customer_flags(stats: CustomerStats, policy: DealPolicy) -> list[Flag]:
    if stats.past_deals == 0:
        return [Flag("NEW_CUSTOMER", "info", "عميل جديد، مفيش تاريخ سداد نحكم بيه.")]
    flags = []
    max_late = policy.value("DEAL-LATE-DAYS-001")
    if stats.avg_days_late is not None and stats.avg_days_late > max_late:
        msg = f"العميل بيتأخر في المتوسط {stats.avg_days_late} يوم، والحد {max_late} يوم."
        flags.append(Flag("CUSTOMER_PAYS_LATE", "review", msg, "DEAL-LATE-DAYS-001"))
    max_share = policy.value("DEAL-CONCENTRATION-001")
    if stats.share_12m_pct > max_share:
        msg = f"العميل هيبقى {stats.share_12m_pct}% من إيراد آخر 12 شهر، أكتر من {max_share}%."
        flags.append(Flag("CUSTOMER_CONCENTRATION", "review", msg, "DEAL-CONCENTRATION-001"))
    return flags


def evaluate_deal(
    deal: Deal, policy: DealPolicy, history: list[PastDeal] | None = None
) -> DealReport:
    e = evaluate_economics(deal, policy)
    flags = _margin_flags(e, policy) + _terms_flags(deal, e, policy)

    stats = unusual = None
    if history is None:
        flags.append(
            Flag("NO_HISTORY", "info", "مفيش صفقات قديمة، فالعميل والصفقة مااتقارنوش.")
        )
    else:
        stats = customer_stats(history, deal.customer, deal.deal_date, e.net_revenue)
        flags += _customer_flags(stats, policy)
        if e.pocket_margin_pct is not None:
            point = DealPoint(e.pocket_margin_pct, e.discount_pct, deal.payment_days, e.net_revenue)
            min_history = int(policy.value("DEAL-ANOMALY-MIN-HISTORY-001"))
            unusual = check_unusual(history, point, min_history)
            if unusual.unusual:
                msg = "الصفقة مش شبه الصفقات اللي فاتت: " + "، ".join(unusual.reasons) + "."
                flags.append(Flag("UNUSUAL_DEAL", "review", msg))

    worst = max((RANK[f.severity] for f in flags), default=0)
    verdict: Verdict = {0: "approve", 1: "review", 2: "reject"}[worst]

    warnings = []
    if policy.unconfirmed:
        warnings.append(
            f"{len(policy.unconfirmed)} من حدود السياسة لسه على القيم الافتراضية بتاعة FDG. "
            "صاحب المنشأة لازم يحددها في rules/deal_policy.yaml."
        )
    return DealReport(deal, verdict, e, flags, stats, unusual, warnings)
