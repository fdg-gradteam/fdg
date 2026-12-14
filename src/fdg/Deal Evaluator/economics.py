"""The deal's money, as a pocket price waterfall (Marn & Rosiello, 1992).

From the list price down to what the company really keeps: discount, product cost, cost to serve
(Kaplan & Anderson, 2004) and the cost of waiting for the money (Deloof, 2003).
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from models import Deal
from policy import DealPolicy

CENT = Decimal("0.01")
DAYS_IN_YEAR = Decimal("365")


def money(x: Decimal) -> Decimal:
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class Step:
    key: str
    label: str  # Arabic, for the page
    amount: Decimal  # negative = taken away


@dataclass(frozen=True)
class Economics:
    list_revenue: Decimal
    discount: Decimal
    net_revenue: Decimal
    product_cost: Decimal
    freight_cost: Decimal
    other_cost_to_serve: Decimal
    financing_cost: Decimal
    pocket_margin: Decimal
    pocket_margin_pct: Decimal | None  # None when net revenue is zero
    discount_pct: Decimal | None  # overall discount as % of the list revenue
    lines_below_cost: list[str]  # products sold under their unit cost

    def waterfall(self) -> list[Step]:
        return [
            Step("list_revenue", "الإيراد بسعر القايمة", self.list_revenue),
            Step("discount", "الخصم", -self.discount),
            Step("net_revenue", "صافي الإيراد", self.net_revenue),
            Step("product_cost", "تكلفة البضاعة", -self.product_cost),
            Step("freight_cost", "الشحن", -self.freight_cost),
            Step("other_cost_to_serve", "تكاليف خدمة العميل التانية", -self.other_cost_to_serve),
            Step("financing_cost", "تكلفة فترة السداد", -self.financing_cost),
            Step("pocket_margin", "الربح الحقيقي", self.pocket_margin),
        ]


def evaluate_economics(deal: Deal, policy: DealPolicy) -> Economics:
    list_revenue = Decimal("0")
    discount = Decimal("0")
    product_cost = Decimal("0")
    below_cost = []
    for line in deal.lines:
        line_list = line.quantity * line.unit_list_price
        line_discount = line_list * line.discount_pct / 100
        list_revenue += line_list
        discount += line_discount
        product_cost += line.quantity * line.unit_cost
        if line.unit_list_price * (100 - line.discount_pct) / 100 < line.unit_cost:
            below_cost.append(line.product)

    list_revenue, discount, product_cost = money(list_revenue), money(discount), money(product_cost)
    net_revenue = list_revenue - discount
    rate = policy.value("DEAL-FINRATE-001")
    financing_cost = money(net_revenue * rate / 100 * deal.payment_days / DAYS_IN_YEAR)
    pocket_margin = (
        net_revenue - product_cost - deal.freight_cost - deal.other_cost_to_serve - financing_cost
    )

    return Economics(
        list_revenue=list_revenue,
        discount=discount,
        net_revenue=net_revenue,
        product_cost=product_cost,
        freight_cost=money(deal.freight_cost),
        other_cost_to_serve=money(deal.other_cost_to_serve),
        financing_cost=financing_cost,
        pocket_margin=money(pocket_margin),
        pocket_margin_pct=money(pocket_margin / net_revenue * 100) if net_revenue else None,
        discount_pct=money(discount / list_revenue * 100) if list_revenue else None,
        lines_below_cost=below_cost,
    )
