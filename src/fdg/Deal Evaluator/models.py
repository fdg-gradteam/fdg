"""What a deal looks like. Money is Decimal; a float is refused so nothing is rounded silently."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, BaseModel, BeforeValidator, Field


def _no_float(v: object) -> object:
    if isinstance(v, float):
        raise ValueError('send money as a string or an integer, e.g. "1250.50", not a float')
    return v


def _not_negative(v: Decimal) -> Decimal:
    if v < 0:
        raise ValueError("must not be negative")
    return v


Money = Annotated[Decimal, BeforeValidator(_no_float), AfterValidator(_not_negative)]
Percent = Annotated[Decimal, BeforeValidator(_no_float), Field(ge=0, le=100)]


class DealLine(BaseModel):
    product: str = Field(min_length=1)
    quantity: Annotated[Decimal, BeforeValidator(_no_float), Field(gt=0)]
    unit_list_price: Money
    discount_pct: Percent = Decimal("0")
    unit_cost: Money


class Deal(BaseModel):
    """A sales deal waiting for approval. Prices exclude VAT."""

    deal_id: str = Field(min_length=1)
    customer: str = Field(min_length=1)
    deal_date: date
    lines: list[DealLine] = Field(min_length=1)
    freight_cost: Money = Decimal("0")
    other_cost_to_serve: Money = Decimal("0")
    payment_days: int = Field(ge=0, le=365)
