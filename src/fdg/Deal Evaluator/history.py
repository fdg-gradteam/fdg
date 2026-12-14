"""Past deals: how a customer paid before, and how much of the business they already are."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from economics import money
from pydantic import BaseModel, ValidationError

COLUMNS = [
    "deal_id",
    "deal_date",
    "customer",
    "net_revenue",
    "pocket_margin_pct",
    "discount_pct",
    "payment_days",
    "days_late",
]
BOM = "\N{ZERO WIDTH NO-BREAK SPACE}"  # the byte order mark Excel adds


class HistoryFileError(ValueError):
    """The file can't be used. The message says which row and what to fix."""


class PastDeal(BaseModel):
    deal_id: str
    deal_date: date
    customer: str
    net_revenue: Decimal
    pocket_margin_pct: Decimal
    discount_pct: Decimal
    payment_days: int
    days_late: int | None  # empty = not paid yet or not due yet


def load_deal_history(text: str) -> list[PastDeal]:
    """CSV with the header in COLUMNS. Amounts may use commas: 1,250.50."""
    reader = csv.DictReader(io.StringIO(text.removeprefix(BOM)))
    header = [h.strip() for h in (reader.fieldnames or [])]
    missing = [c for c in COLUMNS if c not in header]
    if missing:
        raise HistoryFileError(
            f"Missing columns: {', '.join(missing)}. The first row must be: {','.join(COLUMNS)}"
        )
    deals = []
    for row_no, raw in enumerate(reader, start=2):  # row 1 is the header
        row = {k.strip(): (v or "").strip().replace(",", "") for k, v in raw.items() if k}
        if not any(row.values()):
            continue  # empty lines at the end of the file
        row["days_late"] = row["days_late"] or None
        try:
            deals.append(PastDeal.model_validate(row))
        except ValidationError as e:
            column = e.errors()[0]["loc"][0]
            raise HistoryFileError(
                f"Row {row_no}, column '{column}': '{row.get(column, '')}' can't be read."
            ) from None
    return deals


def demo_history_csv() -> str:
    return (Path(__file__).resolve().parent / "history.csv").read_text(encoding="utf-8")


@dataclass(frozen=True)
class CustomerStats:
    customer: str
    past_deals: int
    avg_days_late: Decimal | None  # None = no paid deals to judge from
    revenue_12m: Decimal  # this customer, last 12 months, before this deal
    share_12m_pct: Decimal  # this customer's share of all revenue, including this deal


def customer_stats(
    history: list[PastDeal], customer: str, as_of: date, new_revenue: Decimal
) -> CustomerStats:
    def is_mine(d: PastDeal) -> bool:
        return d.customer.casefold() == customer.casefold()

    past = [d for d in history if is_mine(d)]
    paid = [d.days_late for d in past if d.days_late is not None]
    start = as_of - timedelta(days=365)
    window = [d for d in history if start < d.deal_date <= as_of]
    mine = sum((d.net_revenue for d in window if is_mine(d)), Decimal("0"))
    total = sum((d.net_revenue for d in window), Decimal("0"))
    share = (mine + new_revenue) / (total + new_revenue) * 100 if total + new_revenue else 0
    return CustomerStats(
        customer=customer,
        past_deals=len(past),
        avg_days_late=money(Decimal(sum(paid)) / len(paid)) if paid else None,
        revenue_12m=money(mine),
        share_12m_pct=money(Decimal(share)),
    )
