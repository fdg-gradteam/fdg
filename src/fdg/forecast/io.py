"""Read monthly history from a CSV file (Excel: File > Save As > CSV UTF-8)."""

from __future__ import annotations

import csv
import io
from decimal import Decimal, InvalidOperation

from pydantic import ValidationError

from fdg.forecast.models import History

COLUMNS = ["month", "revenue", "variable_costs", "fixed_costs"]
BOM = "\N{ZERO WIDTH NO-BREAK SPACE}"  # the byte order mark Excel adds


class HistoryFileError(ValueError):
    """The file can't be used. The message says which row and what to fix."""


def parse_amount(text: str, row_no: int, column: str) -> Decimal:
    cleaned = text.strip().replace(",", "")
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        raise HistoryFileError(
            f"Row {row_no}, column '{column}': '{text}' is not a number."
        ) from None


def load_history_csv(text: str) -> History:
    """CSV with the header month,revenue,variable_costs,fixed_costs. month is YYYY-MM."""
    text = text.removeprefix(BOM)  # Excel's "CSV UTF-8" starts with this mark
    reader = csv.DictReader(io.StringIO(text))
    header = [h.strip() for h in (reader.fieldnames or [])]
    missing = [c for c in COLUMNS if c not in header]
    if missing:
        raise HistoryFileError(
            f"Missing columns: {', '.join(missing)}. The first row must be: {','.join(COLUMNS)}"
        )

    rows = []
    for row_no, raw in enumerate(reader, start=2):  # row 1 is the header
        raw = {k.strip(): (v or "") for k, v in raw.items() if k}
        if not any(v.strip() for v in raw.values()):
            continue  # skip empty lines at the end of the file
        month = raw["month"].strip()
        if len(month) != 7 or month[4] != "-":
            raise HistoryFileError(f"Row {row_no}: month '{month}' must look like 2026-01.")
        rows.append(
            {
                "month": f"{month}-01",
                **{c: parse_amount(raw[c], row_no, c) for c in COLUMNS[1:]},
            }
        )

    try:
        return History(rows=rows)
    except ValidationError as e:
        first = e.errors()[0]
        where = ".".join(str(p) for p in first["loc"])
        raise HistoryFileError(f"{first['msg']} ({where})") from None
